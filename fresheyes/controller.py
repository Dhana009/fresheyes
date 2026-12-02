"""The controller: runs the next step of one target's cycle (spec.md, States).

review takes the target's lock, checks timeouts, starts a cycle when there is
none (or the last one ended and the work changed), and runs what the cycle's
state calls for: round 1 in finding; in fixing, first the rewrite check, then
nothing while a finding is unmarked, the person for contests only, or the fix
(the fresh fixer, or the author's own) and a checking round. decide marks a
finding; rule records the person's ruling. Every call ends by writing the
report and returning the command output and its exit code.
"""

import datetime
import difflib
import os

from fresheyes import cause
from fresheyes import checking
from fresheyes import constants
from fresheyes import context as context_lib
from fresheyes import discovery
from fresheyes import fixing
from fresheyes import kinds
from fresheyes import notices
from fresheyes import project
from fresheyes import queue
from fresheyes import report
from fresheyes import request as request_lib
from fresheyes import rewrite
from fresheyes import run as run_lib
from fresheyes import selfcheck
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import states
from fresheyes import store as store_lib
from fresheyes import userconfig

PASSED = states.PASSED
CLOSED = states.CLOSED
REWRITTEN = states.REWRITTEN
ENDED = states.ENDED
WAITING = states.WAITING
FINDING = states.FINDING
FIXING = states.FIXING
CHECKING = states.CHECKING
INCOMPLETE = states.INCOMPLETE
_EXIT = {PASSED: constants.EXIT_DONE, FIXING: constants.EXIT_AUTHOR,
         INCOMPLETE: constants.EXIT_AUTHOR, FINDING: constants.EXIT_AUTHOR,
         CHECKING: constants.EXIT_AUTHOR, WAITING: constants.EXIT_PERSON,
         CLOSED: constants.EXIT_PERSON}


class ReviewError(ValueError):
    """An error the front door reports with exit 2."""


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
    if kinds.matches(name, kind.get('deny_paths') or []):
        raise ReviewError(f'{name} matches deny_paths of kind {kind_name}: '
                          'it is never copied for a reviewer')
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
        context = context_lib.Context(store, work, from_hook, budget)
        context.request = (request_abs, request_name)
        cycle = store.latest()
        cycle = check_timeout(store, cycle)
        before = _where(cycle)
        if cycle is None or cycle['state'] in ENDED:
            if cycle is not None and _unchanged(store, cycle, work):
                return output(context, cycle)
            cycle = start_cycle(context, settings_now, kind_name, kind,
                                request_abs, request_name)
        result = advance(context, cycle)
        _notify_move(store, before, result[0])
        return result
    except (ValueError, OSError) as error:
        raise ReviewError(str(error)) from error
    finally:
        state.free_lock(lock)


def _where(cycle):
    """Returns (cycle number, state) of a cycle, or None."""
    return None if cycle is None else (cycle['cycle'], cycle['state'])


def _notify_move(store, before, out):
    """Appends a notice for a move into waiting_for_person or into a pass
    with warnings (notices.py)."""
    after = (out['cycle'], out['state'])
    if after == before:
        return
    if out['state'] == WAITING:
        notices.add(store.project_root, store.target,
                    f'fresheyes: {store.target} waits for you',
                    f'{out["waiting_for"]}: {userconfig.bin_command()} status '
                    f'{store.target}')
    elif out['state'] == PASSED and out['warnings']:
        notices.add(store.project_root, store.target,
                    f'fresheyes: {store.target} passed with a warning',
                    '; '.join(out['warnings']))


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
        context_lib.record(store, cycle, {}, ended_by='timeout')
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
                request_name, carry_request=None):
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
    for name in constants.STEPS:
        run_lib.check_effort(settings_lib.step(settings, name).get(
            'effort', 'medium'))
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
    words = carry_request or request_lib.read(context.work, kind,
                                              request_abs, request_name)
    cycle = {
        'cycle': number, 'target': store.target, 'kind': kind_name,
        'kind_def': kind, 'state': FINDING, 'round': 1, 'last_round': 1,
        'settings': settings,
        'settings_hash': context_lib.settings_hash(settings),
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
        'ignored': kinds.ignored_settings(settings),
    }
    store.write_file(number, 'request.md', words.get('text') or
                     '(no request)\n')
    if cycles_without_pass(store) >= settings['cycle_cap']:
        states.wait(cycle, 'cycle_cap', state.now())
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
             'ignored': cycle.get('ignored', []),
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
    return output(context_lib.Context(store, store.read_work() or ''), cycle)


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


def advance(context, cycle):
    """Runs what the cycle's state calls for; returns (output, code)."""
    if cycle['state'] in (FIXING, INCOMPLETE) and cycle.get('write_back'):
        fixing.finish_write_back(context, cycle)
    if cycle['state'] in (FIXING, INCOMPLETE):
        why = _new_work(context, cycle)
        if why:
            cycle = _rewritten(context, cycle, why)
    phase = cycle.get('resume') or cycle['state']
    if cycle['state'] == FINDING or (cycle['state'] == INCOMPLETE and
                                     phase == FINDING):
        discovery.run(context, cycle)
    elif cycle['state'] == FIXING and phase == FIXING:
        cycle = _fixing(context, cycle)
    elif cycle['state'] in (FIXING, INCOMPLETE):
        cycle = _fix_then_check(context, cycle, phase)
    return output(context, cycle)


def _new_work(context, cycle):
    """Returns why the target's change is new work, or None."""
    store = context.store
    left = store.read_copy(cycle['cycle'], cycle['round']) or ''
    if cycle.get('left_hash') == context_lib.text_hash(context.work):
        # Unchanged since the cycle left it (the fixer's write-back
        # included): only the rewrite_share measure applies.
        left_text = context.work
    elif cycle.get('left_hash') != context_lib.text_hash(left):
        left_text = store.read_file(cycle['cycle'], 'fixer-copy.md') or left
    else:
        left_text = left
    return rewrite.new_work(cycle, store.read_list(cycle['cycle']),
                            left_text, context.work, left)


def _rewritten(context, cycle, why):
    """Ends the cycle rewritten and starts a new one (design.md, step 2)."""
    store = context.store
    cycle['state'] = REWRITTEN
    cycle['ended_by'] = 'rewritten'
    store.write_cycle(cycle)
    context_lib.record(store, cycle, {}, ended_by='rewritten')
    context.notes.append(f'cycle {cycle["cycle"]} ended rewritten: {why}; '
                         'a new cycle starts with a full discovery')
    settings_now = settings_lib.load(store.project_root)
    kind_name, kind = kinds.kind_for(store.target, settings_now)
    request_abs, request_name = context.request
    old = cycle['their_words']
    carry = (old if request_abs is None and old.get('source') != 'none' and
             not old['source'].startswith('the work') else None)
    return start_cycle(context, settings_now, kind_name, kind, request_abs,
                       request_name, carry_request=carry)


def _fixing(context, cycle):
    """fixing: nothing while a finding is unmarked; the person when only
    contests are left; else the fix and a checking round.

    Returns:
        The cycle the call ends in (a new one when the fix was a rewrite).
    """
    store = context.store
    findings = store.read_list(cycle['cycle'])
    if states.all_done(findings):
        cycle['state'] = PASSED
        cycle['ended_by'] = 'person'
        store.write_cycle(cycle)
        context_lib.record(store, cycle, {}, ended_by='person')
        return cycle
    if any(f['status'] == 'open' for f in findings):
        return cycle
    if not any(f['status'] == 'marked_fix' for f in findings):
        states.wait(cycle, 'contests', state.now())
        store.write_cycle(cycle)
        context_lib.record(store, cycle, {})
        return cycle
    return _fix_then_check(context, cycle, FIXING)


def _fix_then_check(context, cycle, phase):
    """Makes the fix (fresh fixer) or takes the author's, then checks.

    Returns:
        The cycle the call ends in: a new one when the fixer's write-back
        was new work (the rewrite row), else this one.
    """
    store = context.store
    findings = store.read_list(cycle['cycle'])
    if phase == FIXING:
        if cycle['settings']['fixer'] == 'fresh':
            if not fixing.run(context, cycle, findings):
                return cycle
            why = _new_work(context, cycle)
            if why:
                cycle = _rewritten(context, cycle, why)
                if cycle['state'] == FINDING:
                    discovery.run(context, cycle)
                return cycle
        elif context_lib.text_hash(context.work) == cycle.get('left_hash'):
            context.notes.append('make the fixes marked fix in the target, '
                                 'then run review again')
            return cycle
    checking.run(context, cycle, findings, cause_step=cause.run)
    return cycle


def decide(project_root, target, finding_id, mark, evidence=None, cwd=None):
    """Marks one finding fix or contest (the author's decide).

    Returns:
        (output, code).

    Raises:
        ReviewError: no such finding, a cycle not in fixing, a contest
            without evidence, a contest on an upheld finding, or a held
            lock.
    """
    try:
        name = project.target(project_root, target, cwd)
    except ValueError as error:
        raise ReviewError(str(error)) from error
    if mark not in ('fix', 'contest'):
        raise ReviewError(f'unknown mark {mark}: fix or contest')
    if mark == 'contest' and not (evidence or '').strip():
        raise ReviewError('a contest needs --evidence')
    store = store_lib.Store(project_root, name)
    lock = state.take_lock(store.dir)
    if lock is None:
        raise ReviewError(f'{name} is being reviewed by another process')
    try:
        cycle = store.latest()
        if cycle is None or cycle['state'] != FIXING:
            raise ReviewError(f'{name} has no cycle waiting for marks')
        findings = store.read_list(cycle['cycle'])
        finding = next((f for f in findings if f['id'] == finding_id), None)
        if finding is None or finding['status'] not in ('open', 'marked_fix',
                                                         'contested'):
            raise ReviewError(f'{finding_id} is not an open finding of '
                              f'{name}')
        if mark == 'contest' and finding.get('upheld'):
            raise ReviewError(f'{finding_id}: the person upheld it, so the '
                              'contest is lost; mark it fix')
        finding['status'] = 'marked_fix' if mark == 'fix' else 'contested'
        entry = {'finding': finding_id, 'mark': mark}
        if mark == 'contest':
            entry['evidence'] = evidence
            finding['contest'] = evidence
        store.append(cycle['cycle'], store_lib.DECISIONS,
                     dict(entry, time=state.now()))
        store.write_list(cycle['cycle'], findings)
        queue.add(project_root, name, 'decide')
        return output(context_lib.Context(store, store.read_work() or ''),
                      cycle)
    finally:
        state.free_lock(lock)


def rule(project_root, target, on, ruling, text=None, session=None):
    """Records and applies one ruling typed by the person.

    Returns:
        (output, code).

    Raises:
        ReviewError: a ruling that does not fit the state or the finding.
    """
    try:
        name = project.target(project_root, target, project_root)
    except ValueError as error:
        raise ReviewError(str(error)) from error
    store = store_lib.Store(project_root, name)
    lock = state.take_lock(store.dir)
    if lock is None:
        raise ReviewError(f'{name} is being reviewed by another process')
    try:
        cycle = check_timeout(store, store.latest())
        if cycle is None:
            raise ReviewError(f'{name} has no cycle')
        findings = store.read_list(cycle['cycle'])
        before = _where(cycle)
        problem = states.apply_ruling(cycle, findings, on, ruling,
                                      cycle['settings']['incomplete_limit'])
        if problem:
            raise ReviewError(problem)
        store.append(cycle['cycle'], store_lib.RULINGS,
                     {'target': name, 'on': on, 'ruling': ruling,
                      'text': text, 'session': session, 'time': state.now()})
        store.write_list(cycle['cycle'], findings)
        store.write_cycle(cycle)
        if cycle['state'] in ENDED:
            context_lib.record(store, cycle, {}, ended_by=cycle['ended_by'])
        result = output(context_lib.Context(store, store.read_work() or ''),
                        cycle)
        _notify_move(store, before, result[0])
        return result
    finally:
        state.free_lock(lock)
