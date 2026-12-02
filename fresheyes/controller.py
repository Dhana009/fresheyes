"""The controller: runs the next step of one target's cycle (spec.md, States).

review takes the target's lock, checks timeouts, starts a cycle when there is
none (or the last one ended and the work changed), and runs what the cycle's
state calls for: round 1 (discovery) in finding. Every call ends by writing
the report and returning the command output and its exit code.
"""

import datetime
import difflib
import hashlib
import json
import os

from fresheyes import cards
from fresheyes import constants
from fresheyes import kinds
from fresheyes import merge
from fresheyes import project
from fresheyes import report
from fresheyes import request as request_lib
from fresheyes import run as run_lib
from fresheyes import selfcheck
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import store as store_lib

PASSED = 'passed'
CLOSED = 'closed_unresolved'
REWRITTEN = 'rewritten'
ENDED = (PASSED, CLOSED, REWRITTEN)
WAITING = 'waiting_for_person'
FINDING = 'finding'
FIXING = 'fixing'
CHECKING = 'checking'
INCOMPLETE = 'incomplete'
_SCHEMAS = os.path.join('fresheyes', 'schemas')
_EXIT = {PASSED: constants.EXIT_DONE, FIXING: constants.EXIT_AUTHOR,
         INCOMPLETE: constants.EXIT_AUTHOR, FINDING: constants.EXIT_AUTHOR,
         CHECKING: constants.EXIT_AUTHOR, WAITING: constants.EXIT_PERSON,
         CLOSED: constants.EXIT_PERSON}


class ReviewError(ValueError):
    """An error the front door reports with exit 2."""


def schema(step):
    """Returns a step's answer schema."""
    path = os.path.join(settings_lib.plugin_root(), _SCHEMAS,
                        f'{step.replace("_", "-")}.json')
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def settings_hash(settings):
    """Returns a short fingerprint of a cycle's settings."""
    text = json.dumps(settings, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def text_hash(text):
    """Returns a fingerprint of a text."""
    return hashlib.sha256((text or '').encode()).hexdigest()


class Context:
    """What one review call works with.

    Attributes:
        store: The target's Store.
        work: The target's text as the call found it.
        from_hook: Whether the automatic review hook started the call.
        budget: A function returning whether one more wave of processes fits
            (the hook's time limit), or None.
        notes: Lines for the report.
        warnings: Warnings for the output.
    """

    def __init__(self, store, work, from_hook=False, budget=None):
        self.store = store
        self.work = work
        self.from_hook = from_hook
        self.budget = budget
        self.notes = []
        self.proposals = []
        self.changes = []
        self.dropped = []

    def parallel(self, settings):
        """Returns how many processes run at once: all of a step's at once
        when the hook started the review (spec.md, Automatic review)."""
        if self.from_hook:
            if settings['parallel'] != settings['max_runs']:
                note = ('the automatic review ran each wave of processes at '
                        f'once (parallel {settings["parallel"]} is not used '
                        'by the hook)')
                if note not in self.notes:
                    self.notes.append(note)
            return settings['max_runs']
        return settings['parallel']


def review(project_root, target, request_file=None, from_hook=False,
           budget=None, cwd=None):
    """Runs the next step of a target's cycle.

    Args:
        project_root: The project root.
        target: The target as the caller named it.
        request_file: review --request, or None.
        from_hook: Whether the automatic review hook runs it.
        budget: See Context.
        cwd: The caller's working folder.

    Returns:
        (the command output, its exit code).

    Raises:
        ReviewError: an unknown kind, unreadable work or request, a bad kind
            or perspective, a held lock, claude missing or too old, or the
            self-check not passed.
    """
    try:
        name = project.target(project_root, target, cwd)
        settings_now = settings_lib.load(project_root)
        kind_name, kind = kinds.kind_for(name, settings_now)
    except ValueError as error:
        raise ReviewError(str(error)) from error
    store = store_lib.Store(project_root, name)
    work = store.read_work()
    if work is None:
        raise ReviewError(f'unreadable work: {name}')
    request_abs = None
    request_name = None
    if request_file:
        request_abs = os.path.realpath(os.path.join(cwd or os.getcwd(),
                                                    request_file))
        request_name = request_file
    problem = selfcheck.ensure(settings_now, project_root)
    if problem:
        raise ReviewError(problem)
    lock = state.take_lock(store.dir)
    if lock is None:
        raise ReviewError(f'{name} is being reviewed by another process')
    try:
        context = Context(store, work, from_hook, budget)
        cycle = store.latest()
        cycle = check_timeout(store, cycle)
        if cycle is None or cycle['state'] in ENDED:
            if cycle is not None and _unchanged(store, cycle, work):
                return output(context, cycle)
            cycle = start_cycle(context, settings_now, kind_name, kind,
                                request_abs, request_name)
        return advance(context, cycle)
    except (ValueError, OSError) as error:
        raise ReviewError(str(error)) from error
    finally:
        state.free_lock(lock)


def _unchanged(store, cycle, work):
    """Returns whether the work equals the copy an ended cycle left."""
    last = store.read_copy(cycle['cycle'], cycle.get('last_round', 1))
    return last is not None and last == work


def check_timeout(store, cycle):
    """Closes a cycle that waited for the person past person_timeout_days."""
    if cycle is None or cycle['state'] != WAITING:
        return cycle
    since = cycle.get('waiting_since')
    days = cycle['settings']['person_timeout_days']
    if since and _days_since(since) >= days:
        cycle['state'] = CLOSED
        cycle['ended_by'] = 'timeout'
        store.write_cycle(cycle)
        record(store, cycle, {}, ended_by='timeout')
    return cycle


def _days_since(stamp):
    """Returns the days from an ISO time to now."""
    then = datetime.datetime.fromisoformat(stamp)
    now = datetime.datetime.now(datetime.timezone.utc)
    return (now - then).total_seconds() / 86400


def cycles_without_pass(store):
    """Returns how many of the last cycles in a row ended without a pass,
    counting only cycles that reached a checking round; a new_cycle ruling
    restarts the count."""
    count = 0
    for number in reversed(store.cycles()):
        cycle = store.read_cycle(number) or {}
        if cycle.get('state') == PASSED:
            break
        if cycle.get('state') in ENDED and cycle.get('reached_checking'):
            count += 1
        if cycle.get('cap_reset'):
            break
    return count


def start_cycle(context, settings, kind_name, kind, request_abs,
                request_name):
    """Starts a new cycle: the pass bar and settings fixed for it.

    Returns:
        The new cycle, in finding, or waiting_for_person (cycle_cap).
    """
    store = context.store
    numbers = store.cycles()
    previous = store.read_cycle(numbers[-1]) if numbers else None
    number = (numbers[-1] + 1) if numbers else 1
    changed = None
    size = len(context.work.splitlines())
    if previous is not None and previous['state'] == PASSED:
        passed_copy = store.read_copy(previous['cycle'],
                                      previous.get('last_round', 1)) or ''
        changed = sorted(changed_lines(passed_copy, context.work))
        size = len(changed)
    row = kinds.size_row(kind, size)
    every = kinds.perspectives(settings)
    names = list(row['perspectives'])
    if 'intent' not in names:
        raise kinds.KindError(f'kind {kind_name}: a size row without intent')
    missing = [one for one in names if one not in every]
    if missing:
        raise kinds.KindError(f'kind {kind_name}: unknown perspective(s) '
                              f'{", ".join(missing)}')
    runs = kinds.runs_of(row, settings)
    if len(names) * runs > settings['max_runs']:
        raise kinds.KindError(
            f'kind {kind_name}: {len(names)} perspectives x {runs} runs is '
            f'more than max_runs {settings["max_runs"]}')
    items = [item['id'] for one in names for item in every[one]['items']]
    words = request_lib.read(context.work, kind, request_abs, request_name)
    cycle = {
        'cycle': number, 'target': store.target, 'kind': kind_name,
        'kind_def': kind, 'state': FINDING, 'round': 1, 'last_round': 1,
        'settings': settings, 'settings_hash': settings_hash(settings),
        'pass_bar': {'blocking': kind.get('pass_blocking', 'Major'),
                     'items': items, 'severities': kinds.severities(kind)},
        'perspectives': names, 'runs': runs, 'size': size,
        'changed_lines': changed, 'their_words': words,
        'incomplete_tries': 0, 'incomplete_causes': [],
        'waiting_reason': None, 'waiting_since': None,
        'round_cap': settings['round_cap'], 'extra_round': False,
        'more_room': 0, 'reached_checking': False, 'late': [],
        'started_at': state.now(), 'ended_by': None, 'verdicts': {},
        'cap_reset': False, 'left_hash': None, 'proposal_count': 0,
    }
    store.write_file(number, 'request.md', words.get('text') or
                     '(no request)\n')
    if cycles_without_pass(store) >= settings['cycle_cap']:
        wait(cycle, 'cycle_cap')
    store.write_cycle(cycle)
    return cycle


def changed_lines(old, new):
    """Returns the line numbers of new (from 1) that differ from old."""
    matcher = difflib.SequenceMatcher(a=old.splitlines(), b=new.splitlines(),
                                      autojunk=False)
    lines = set()
    for tag, _, _, start, end in matcher.get_opcodes():
        if tag in ('replace', 'insert'):
            lines.update(range(start + 1, end + 1))
        elif tag == 'delete':
            lines.add(max(1, start))
    return lines


def wait(cycle, reason):
    """Moves a cycle to waiting_for_person."""
    cycle['state'] = WAITING
    cycle['waiting_reason'] = reason
    cycle['waiting_since'] = state.now()


def advance(context, cycle):
    """Runs what the cycle's state calls for; returns (output, code)."""
    resume = cycle.get('resume', FINDING)
    if cycle['state'] == FINDING or (cycle['state'] == INCOMPLETE and
                                     resume == FINDING):
        round_one(context, cycle)
    return output(context, cycle)


def _prepare(job_folder, target, text, pages):
    """Copies the work and the knowledge pages into a run folder."""
    run_lib.copy_text(job_folder, target, text)
    return cards.copy_knowledge(job_folder, pages)


def round_one(context, cycle):
    """Round 1: discovery runs per perspective, merged by code."""
    store = context.store
    settings = cycle['settings']
    store.save_copy(cycle['cycle'], 1, context.work)
    cycle['left_hash'] = text_hash(context.work)
    every = kinds.perspectives(settings)
    judged = [name for name in cycle['perspectives']
              if not (name == 'intent' and
                      cycle['their_words'].get('source') == 'none')]
    jobs = []
    for name in judged:
        perspective = every[name]
        texts, pages = cards.perspective_prompt(perspective, settings)
        for number in range(1, cycle['runs'] + 1):
            folder = run_lib.make_run_folder()
            knowledge = _prepare(folder, store.target, context.work, pages)
            jobs.append(run_lib.Job(
                step='discovery', perspective=name,
                card=cards.discovery(store.target, perspective, cycle,
                                     settings, knowledge),
                schema=schema('discovery'),
                prompt_file=cards.write_prompt(folder, texts),
                run_folder=folder, label=f'{name}-{number}'))
    outcomes = run_jobs(context, jobs, settings)
    if outcomes is None:
        return
    failed = [f'{job.label}: {out.error}' for job, out in
              zip(jobs, outcomes) if out.error]
    tokens = sum(out.tokens for out in outcomes)
    if failed:
        incomplete(context, cycle, failed, tokens)
        return
    runs = []
    for job, out in zip(jobs, outcomes):
        found = []
        for item in out.answer['items']:
            for finding in item['findings']:
                found.append(dict(finding, item=item['item']))
        kept, cut = merge.keep_most_severe(found, settings['max_findings'])
        if cut:
            context.notes.append(
                f'process {job.label} reported {len(found)} findings; '
                f'kept its {len(kept)} most severe (max_findings)')
        runs.append({'perspective': job.perspective,
                     'run': job.label.rsplit('-', 1)[1], 'findings': kept})
    work = merge.Work(context.work)
    merged = merge.round_one(runs, work, cycle['pass_bar'], cycle['cycle'],
                             settings['break_context_lines'],
                             set(cycle['changed_lines'])
                             if cycle['changed_lines'] is not None else None)
    context.dropped.extend(merged['dropped'])
    verdicts = merged['verdicts']
    if cycle['their_words'].get('source') == 'none':
        for item in verdicts:
            if item.startswith('intent.'):
                verdicts[item] = 'not_judged'
    cycle['verdicts'] = verdicts
    for index, late in enumerate(merged['late'], 1):
        cycle['late'].append(dict(late, id=f'c{cycle["cycle"]}-r1-late-'
                                            f'{index}', round=1))
    store.write_list(cycle['cycle'], merged['list'])
    cycle['incomplete_tries'] = 0
    blocking = [f for f in merged['list'] if f['status'] == 'open']
    if blocking:
        cycle['state'] = FIXING
    else:
        cycle['state'] = PASSED
        cycle['ended_by'] = 'round_1'
    cycle['resume'] = None
    store.write_cycle(cycle)
    record(store, cycle, {'late_finds': [late['id'] for late in
                                          cycle['late'] if late['round'] == 1],
                          'tokens': tokens}, ended_by=cycle['ended_by'])


def run_jobs(context, jobs, settings):
    """Runs one wave of jobs, removing their run folders after.

    Returns:
        The outcomes, or None when the hook's time budget has no room for
        the wave (the round is then incomplete).
    """
    try:
        if context.budget is not None and not context.budget():
            return None
        return run_lib.run_all(jobs, settings, context.store.project_root,
                               context.parallel(settings))
    finally:
        for job in jobs:
            run_lib.remove_run_folder(job.run_folder)


def incomplete(context, cycle, causes, tokens=0, fixer_budget=False):
    """A round that could not finish: its answers are discarded and the round
    number does not move; incomplete_limit times in a row go to the person.
    """
    cycle['incomplete_tries'] += 1
    cycle['incomplete_causes'].append('fixer_budget' if fixer_budget
                                      else 'reviewers_failed')
    context.notes.extend(f'incomplete: {cause}' for cause in causes)
    if cycle['incomplete_tries'] >= cycle['settings']['incomplete_limit']:
        tries = cycle['incomplete_causes'][-cycle['incomplete_tries']:]
        reason = ('fixer_budget' if all(one == 'fixer_budget'
                                        for one in tries)
                  else 'reviewers_failed')
        cycle['resume'] = cycle.get('resume') or _phase_of(cycle)
        wait(cycle, reason)
    else:
        cycle['resume'] = _phase_of(cycle)
        cycle['state'] = INCOMPLETE
    context.store.write_cycle(cycle)
    record(context.store, cycle, {'tokens': tokens})


def _phase_of(cycle):
    """Returns which part of a round an incomplete cycle reruns."""
    if cycle['state'] in (FINDING, CHECKING, FIXING):
        return cycle['state']
    return cycle.get('resume') or FINDING


def record(store, cycle, values, ended_by=None):
    """Appends one round record to reviews.jsonl."""
    entry = {'cycle': cycle['cycle'], 'round': cycle['round'],
             'settings_hash': cycle['settings_hash'], 'fixed': [],
             'not_fixed': [], 'failed_repairs': {}, 'change_findings': [],
             'late_finds': [], 'state': cycle['state'],
             'ended_by': ended_by, 'tokens': 0, 'time': state.now()}
    entry.update(values)
    store.append_record(entry)


def _warnings(cycle):
    """Returns a passed cycle's warnings: a late Blocker, intent not judged.
    """
    if cycle['state'] != PASSED:
        return []
    found = []
    for late in cycle.get('late', []):
        if late['severity'] == 'Blocker':
            found.append(f'a late find of Blocker severity: {late["id"]} '
                         f'{late["item"]}, line '
                         f'{late["location"].get("line")}')
    if cycle['their_words'].get('source') == 'none':
        found.append('intent not judged: no request was given')
    return found


def output(context, cycle):
    """Writes the report; returns (the command output, its exit code)."""
    store = context.store
    findings = store.read_list(cycle['cycle'])
    unmarked = ([f['id'] for f in findings if f['status'] == 'open']
                if cycle['state'] == FIXING else [])
    data = {
        'target': store.target, 'cycle': cycle['cycle'],
        'round': cycle['round'], 'state': cycle['state'],
        'open': [f['id'] for f in findings
                 if f['status'] in ('open', 'marked_fix', 'contested')],
        'unmarked': unmarked, 'late_finds': len(cycle.get('late', [])),
        'waiting_for': (cycle['waiting_reason']
                        if cycle['state'] == WAITING else None),
        'warnings': _warnings(cycle), 'proposals': context.proposals,
        'report': store.report_path(cycle['cycle']),
    }
    extra = {'warnings': data['warnings'], 'late': cycle.get('late', []),
             'notes': context.notes, 'proposals': [
                 f'{p["proposal"]} for {p["finding"]}: {p["assumption"]} '
                 f'({p["evidence"]})' for p in store.read(
                     cycle['cycle'], store_lib.PROPOSALS)],
             'changes': context.changes, 'dropped': context.dropped,
             'waiting_for': data['waiting_for']}
    text = report.build(store.target, cycle, findings, extra,
                        cycle['settings'])
    state.write_text(data['report'], text)
    data['line'] = report.chat_line(store.target, cycle, data,
                                    cycle['settings'])
    return data, _EXIT.get(cycle['state'], constants.EXIT_DONE)


def status(project_root, target, cwd=None):
    """Returns (output, code) for a target's latest cycle; runs nothing but
    the timeout check."""
    try:
        name = project.target(project_root, target, cwd)
    except ValueError as error:
        raise ReviewError(str(error)) from error
    store = store_lib.Store(project_root, name)
    cycle = check_timeout(store, store.latest())
    if cycle is None:
        return ({'target': name, 'cycle': 0, 'round': 0, 'state': None,
                 'open': [], 'unmarked': [], 'late_finds': 0,
                 'waiting_for': None, 'warnings': [], 'proposals': [],
                 'report': None}, constants.EXIT_DONE)
    return output(Context(store, store.read_work() or ''), cycle)


def stats(project_root):
    """Returns how the project's cycles ended: by round, person, rewrite or
    timeout, and how many are still open."""
    counts = {}
    root = os.path.join(state.state_root(project_root), 'targets')
    if not os.path.isdir(root):
        return {'stats': counts}
    for folder in sorted(os.listdir(root)):
        for entry in state.read_jsonl(os.path.join(root, folder,
                                                   store_lib.RECORDS)):
            ended = entry.get('ended_by')
            if ended:
                counts[ended] = counts.get(ended, 0) + 1
    return {'stats': counts}
