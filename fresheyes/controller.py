"""The controller: runs the next step of one review's cycle (spec.md, States).

A review is named by its id (review_id.py): one file of a known kind (the
v0.1 form), or the files given with --work, of kind any. review takes the
review's lock, checks timeouts, starts a cycle when there is
none (or the last one ended and the work changed), and runs what the cycle's
state calls for: round 1 in finding; in fixing, first the rewrite check, then
nothing while a finding is unmarked, the person for contests only, or the fix
(the fresh fixer, or the author's own) and a checking round. decide marks a
finding; rule records the person's ruling. Every call ends by writing the
report and returning the command output and its exit code.
"""

import copy
import datetime
import difflib
import os

from fresheyes import cause
from fresheyes import causes as causes_lib
from fresheyes import checking
from fresheyes import choices as choices_lib
from fresheyes import constants
from fresheyes import context as context_lib
from fresheyes import discovery
from fresheyes import fixing
from fresheyes import kinds
from fresheyes import learn
from fresheyes import levels
from fresheyes import log
from fresheyes import money as money_lib
from fresheyes import notices
from fresheyes import queue
from fresheyes import recheck as recheck_lib
from fresheyes import report
from fresheyes import request as request_lib
from fresheyes import review_id
from fresheyes import rewrite
from fresheyes import run as run_lib
from fresheyes import selfcheck
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import states
from fresheyes import store as store_lib
from fresheyes import userconfig
from fresheyes import weekly

PASSED = states.PASSED
CLOSED = states.CLOSED
REWRITTEN = states.REWRITTEN
ENDED = states.ENDED
WAITING = states.WAITING
FINDING = states.FINDING
FIXING = states.FIXING
CHECKING = states.CHECKING
INCOMPLETE = states.INCOMPLETE
# The options that set a cycle's bar: refused while a cycle is open.
OPTIONS = ('request', 'ask', 'level', 'why', 'checks', 'fixer', 'models',
           'efforts')
_MAX_CHECKS = 10
_WHY_CHARS = 200
_EXIT = {PASSED: constants.EXIT_DONE, FIXING: constants.EXIT_AUTHOR,
         INCOMPLETE: constants.EXIT_AUTHOR, FINDING: constants.EXIT_AUTHOR,
         CHECKING: constants.EXIT_AUTHOR, WAITING: constants.EXIT_PERSON,
         CLOSED: constants.EXIT_PERSON}


class ReviewError(ValueError):
    """An error the front door reports with exit 2."""


def review(project_root, target, request_file=None, from_hook=False,
           budget=None, cwd=None, options=None, transcript=None):
    """Runs the next step of a review's cycle.

    Args:
        project_root: The project root.
        target: The id or file as the caller named it, or None with --work.
        request_file: review --request, or None.
        from_hook: Whether the automatic review hook runs it.
        budget: See Context.
        cwd: The caller's working folder.
        options: The --work form's options: {"work": [paths], "name",
            "ask", "level", "why", "checks": [lines], "fixer"}, and the
            caller's "session" id, or None.
        transcript: The caller's session transcript (the person's own
            messages are the request, request.py), or None.

    Returns:
        (the command output, its exit code).

    Raises:
        ReviewError: an unknown kind, unreadable work or request, a bad kind
            or perspective, a bad path, an option given to an open cycle, a
            held lock, claude missing or too old, or the self-check not
            passed.
    """
    options = dict(options or {})
    options['request'] = request_file
    try:
        settings_now = settings_lib.load(project_root)
        name, paths, kind_name, kind = _name_review(project_root, target,
                                                    options, settings_now,
                                                    cwd)
        options['choices'] = _check_options(options, settings_now)
    except ValueError as error:
        raise ReviewError(str(error)) from error
    store = store_lib.Store(project_root, name)
    # This run is the review the queue waited for (spec.md, Ask first).
    queue.remove(project_root, name)
    request_abs = None
    if request_file:
        request_abs = os.path.realpath(os.path.join(cwd or os.getcwd(),
                                                    request_file))
    problem = selfcheck.ensure(settings_now, project_root)
    if problem:
        raise ReviewError(problem)
    lock = state.take_lock(store.dir)
    if lock is None:
        raise ReviewError(f'{name} is being reviewed by another process')
    try:
        cycle = check_timeout(store, store.latest())
        is_open = cycle is not None and cycle['state'] not in ENDED
        given = [key for key in OPTIONS if options.get(key)]
        if is_open and given:
            raise ReviewError(
                f'{name} has an open cycle: its bar is fixed, so '
                f'{", ".join("--" + key.rstrip("s") for key in given)} '
                f'cannot be given now; run review {name} alone')
        if options.get('work') and store.paths() != paths:
            if is_open:
                raise ReviewError(f'{name} has an open cycle over other '
                                  'files')
            store.write_paths(paths)
        work = store.read_work()
        if work is None:
            raise ReviewError(f'unreadable work: {", ".join(paths)}')
        context = context_lib.Context(store, work, from_hook, budget)
        context.request = (request_abs, request_file)
        context.transcript = transcript
        before = _where(cycle)
        if not is_open:
            if cycle is not None and _unchanged(store, cycle, work):
                return output(context, cycle)
            cycle = start_cycle(context, settings_now, kind_name, kind,
                                request_abs, request_file, options=options)
        result = advance(context, cycle)
        _notify_move(store, before, result[0])
        return result
    except (ValueError, OSError) as error:
        raise ReviewError(str(error)) from error
    finally:
        state.free_lock(lock)


def _name_review(project_root, target, options, settings, cwd):
    """Returns (id, work paths, kind name, kind) for a review command.

    Raises:
        ValueError: both or neither of a target and --work, a bad path or
            name, an unknown kind, or a path a kind's deny_paths match.
    """
    every_kind = kinds.kinds(settings)
    if options.get('work'):
        if target:
            raise ValueError('give an id or --work, not both')
        paths = review_id.work_paths(project_root, options['work'], cwd)
        name = review_id.for_work(paths, options.get('name'))
        kind_name = kinds.ANY
    else:
        if not target:
            raise ValueError('review needs an id, a file or --work')
        if options.get('name'):
            raise ValueError('--name goes with --work')
        name = review_id.resolve(project_root, target, cwd)
        store = store_lib.Store(project_root, name)
        if store.is_work_id():
            paths, kind_name = store.paths(), kinds.ANY
        else:
            paths = [name]
            kind_name, _ = kinds.kind_for(name, settings)
    if kind_name not in every_kind:
        raise ValueError(f'unknown kind: {kind_name}')
    for path in paths:
        for other, one in sorted(every_kind.items()):
            if kinds.matches(path, one.get('deny_paths') or []):
                raise ValueError(f'{path} matches deny_paths of kind '
                                 f'{other}: it is never copied for a '
                                 'reviewer')
    return name, paths, kind_name, every_kind[kind_name]


def _check_options(options, settings):
    """Checks the new cycle's options.

    Returns:
        The agent's model and effort choices: {"models", "efforts"}.

    Raises:
        ValueError: an unknown level or fixer, more than 10 --check lines,
            or a bad --model or --effort, or one above the person's limits.
    """
    if options.get('level') and options['level'] not in kinds.LEVELS:
        raise ValueError(f'unknown level {options["level"]}: light, medium '
                         'or strong')
    if options.get('fixer') and options['fixer'] != 'author':
        raise ValueError('--fixer takes only author')
    checks = options.get('checks') or []
    if len(checks) > _MAX_CHECKS:
        raise ValueError(f'at most {_MAX_CHECKS} --check lines')
    if any(not line.strip() for line in checks):
        raise ValueError('an empty --check line')
    chosen = {'models': choices_lib.parse(options.get('models'), 'model'),
              'efforts': choices_lib.parse(options.get('efforts'), 'effort')}
    choices_lib.check(chosen['models'], chosen['efforts'], settings)
    return chosen


def _where(cycle):
    """Returns (cycle number, state) of a cycle, or None."""
    return None if cycle is None else (cycle['cycle'], cycle['state'])


def _notify_move(store, before, out):
    """Appends a notice for a move into waiting_for_person or into a pass
    with warnings (notices.py)."""
    after = (out['cycle'], out['state'])
    if after == before:
        return
    cycle = store.latest() or {}
    if out['state'] == WAITING:
        notices.add(store.project_root, store.target,
                    f'fresheyes: {store.target} waits for you',
                    f'{out["waiting_for"]}: {userconfig.bin_command()} status '
                    f'{store.target}')
    elif out['state'] == PASSED and _pass_warnings(cycle):
        notices.add(store.project_root, store.target,
                    f'fresheyes: {store.target} passed with a warning',
                    '; '.join(_pass_warnings(cycle)))


def _unchanged(store, cycle, work):
    """Returns whether the work equals the copy an ended cycle left."""
    last = store.read_copy(cycle['cycle'], cycle.get('last_round', 1))
    return last is not None and last.hash() == work.hash()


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
                request_name, carry_request=None, options=None, carry=None):
    """Starts a new cycle: the pass bar, level and settings fixed for it.

    Args:
        context: The Context.
        settings: The settings now.
        kind_name: The kind's name.
        kind: The kind.
        request_abs: --request's absolute path, or None.
        request_name: --request as given, or None.
        carry_request: their_words kept from a rewritten cycle, or None.
        options: The --work form's options (review()), or None.
        carry: A rewritten cycle, whose level, checks, why and fixer the new
            one keeps, or None.

    Returns:
        The new cycle, in finding, or waiting_for_person (cycle_cap or
        confirm_level).
    """
    store = context.store
    options = options or {}
    numbers = store.cycles()
    previous = store.read_cycle(numbers[-1]) if numbers else None
    number = (numbers[-1] + 1) if numbers else 1
    changed = None
    if previous is not None and previous['state'] == PASSED:
        passed_copy = store.read_copy(previous['cycle'],
                                      previous.get('last_round', 1))
        changed = changed_files(passed_copy, context.work)
    for name in constants.STEPS:
        run_lib.check_effort(settings_lib.step(settings, name).get(
            'effort', 'medium'))
    settings = copy.deepcopy(settings)
    checks = list(carry.get('checks') or []) if carry else list(
        options.get('checks') or [])
    words = carry_request or request_lib.read(
        context.work, settings, request_abs, request_name,
        getattr(context, 'transcript', None))
    ask = carry.get('author_ask') if carry else options.get('ask')
    if carry:
        level, level_by = carry['level'], carry['level_by']
        low, warnings = carry.get('level_floor'), []
    else:
        level, level_by, low, warnings = levels.pick(
            options.get('level'), kind, settings, context.work.paths,
            words.get('text', ''))
    fixer_option = carry.get('fixer_option') if carry else options.get(
        'fixer')
    if fixer_option:
        settings['fixer'] = fixer_option
    if context.work.binary and settings['fixer'] != 'author':
        settings['fixer'] = 'author'
        warnings.append('fixer author: the work holds files that are not '
                        f'text ({", ".join(sorted(context.work.binary))}), '
                        'and a fresh fixer edits text copies only')
    why = carry.get('why') if carry else options.get('why')
    chosen = carry.get('choices') if carry else options.get('choices')
    cycle = {
        'cycle': number, 'target': store.target, 'kind': kind_name,
        'kind_def': kind, 'state': FINDING, 'round': 1, 'last_round': 1,
        'settings': settings, 'base_steps': copy.deepcopy(settings['steps']),
        'pass_bar': {'blocking': kind.get('pass_blocking', 'Major'),
                     'items': [], 'severities': kinds.severities(kind)},
        'paths': list(context.work.paths), 'files': len(context.work.paths),
        'text_lines': context.work.lines(),
        'level': level, 'level_by': level_by,
        'level_asked': (carry.get('level_asked') if carry
                        else options.get('level')), 'level_floor': low,
        'why': report.mask(why, settings.get('secret_patterns'))[
            :_WHY_CHARS] if why else None,
        'checks': checks, 'start_warnings': warnings,
        'author_ask': report.mask(ask, settings.get('secret_patterns'))
                      if ask else None,
        'after_ask': log.asked_recently(store.project_root,
                                        options.get('session')),
        'session': options.get('session'),
        'started_by': ('auto' if context.from_hook else 'plugin'
                       if kind.get('gate') == 'plugin' else 'request'),
        'fixer_option': fixer_option, 'choices': chosen,
        'changed_lines': changed, 'their_words': words,
        'incomplete_tries': 0, 'incomplete_causes': [],
        'waiting_reason': None, 'waiting_since': None,
        'extra_round': False,
        'more_room': 0, 'reached_checking': False, 'late': [],
        'started_at': state.now(), 'ended_by': None, 'verdicts': {},
        'cap_reset': False, 'left_hash': None, 'proposal_count': 0,
        'ignored': kinds.ignored_settings(settings),
    }
    every = kinds.with_own(kinds.perspectives(settings), checks)
    levels.apply(cycle, level, every)
    cycle['quoting'] = sorted(item for item in kinds.quoting_items(every)
                              if item in cycle['pass_bar']['items'])
    cycle['not_judged'] = ([item for item in cycle['pass_bar']['items']
                            if kinds.is_request_item(item)]
                           if words.get('source') == 'none' else [])
    cycle['settings_hash'] = context_lib.settings_hash(cycle['settings'])
    store.write_file(number, 'request.md', words.get('text') or
                     '(no request)\n')
    if cycles_without_pass(store) >= settings['cycle_cap']:
        states.wait(cycle, 'cycle_cap', state.now())
    elif settings['confirm_level'] == 'person':
        states.wait(cycle, 'confirm_level', state.now())
    store.write_cycle(cycle)
    return cycle


def changed_files(old, new):
    """Returns {path: changed line numbers} of the files of new that differ
    from old ([] for a changed file that is not text)."""
    changed = {}
    for path in new.paths:
        if old is not None and old.file_hash(path) == new.file_hash(path):
            continue
        if path in new.texts:
            before = old.text(path) if old is not None else ''
            changed[path] = sorted(changed_lines(before, new.texts[path]))
        else:
            changed[path] = []
    return changed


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
    """Returns the output's warnings: those of the cycle's start (a level
    raised, the fixer made author), a model or effort lowered to a limit,
    then a pass's."""
    return (list(cycle.get('start_warnings') or []) +
            list(cycle.get('step_warnings') or []) + _pass_warnings(cycle))


def _pass_warnings(cycle):
    """Returns a passed cycle's warnings: a late Blocker, intent not judged.
    """
    if cycle.get('state') != PASSED:
        return []
    found = []
    for late in cycle.get('late', []):
        if late['severity'] == 'Blocker':
            found.append(f'a late find of Blocker severity: {late["id"]} '
                         f'{late["item"]}, line '
                         f'{late["location"].get("line")}')
    if cycle['their_words'].get('source') == 'none':
        judged = sorted({item if item.startswith('quick.') else
                         item.split('.', 1)[0]
                         for item in cycle.get('not_judged') or []})
        found.append(f'{", ".join(judged) or "intent"} not judged: no '
                     'request from the person')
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
        'level': cycle.get('level'), 'level_by': cycle.get('level_by'),
        'open': [f['id'] for f in findings
                 if f['status'] in ('open', 'marked_fix', 'contested')],
        'unmarked': unmarked, 'late_finds': len(cycle.get('late', [])),
        'waiting_for': (cycle['waiting_reason']
                        if cycle['state'] == WAITING else None),
        'warnings': _warnings(cycle), 'proposals': context.proposals,
        'report': store.report_path(cycle['cycle']),
        'learn': learn.output(store, cycle),
    }
    extra = {'warnings': data['warnings'], 'late': cycle.get('late', []),
             'notes': context.notes, 'proposals': [
                 f'{p["proposal"]} for {p["finding"]}: {p["assumption"]} '
                 f'({p["evidence"]})' for p in store.read(
                     cycle['cycle'], store_lib.PROPOSALS)],
             'changes': context.changes, 'dropped': context.dropped,
             'ignored': cycle.get('ignored', []),
             'waiting_for': data['waiting_for'],
             'learn': data['learn']['next'] if data['learn'] else None,
             'causes': store.read_causes(cycle['cycle']),
             'new_work': cycle.get('new_work') or [],
             'file_changed': cycle.get('file_changed') or [],
             'money': money_lib.summary(store, cycle)}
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
        name = review_id.resolve(project_root, target, cwd)
    except ValueError as error:
        raise ReviewError(str(error)) from error
    store = store_lib.Store(project_root, name)
    cycle = check_timeout(store, store.latest())
    if cycle is None:
        return ({'target': name, 'cycle': 0, 'round': 0, 'state': None,
                 'open': [], 'unmarked': [], 'late_finds': 0,
                 'waiting_for': None, 'warnings': [], 'proposals': [],
                 'report': None}, constants.EXIT_DONE)
    return output(context_lib.Context(store, store.read_work()), cycle)


def stats(project_root):
    """Returns how the project's cycles ended (by round, person, rewrite or
    timeout), and the log's counts of the last 7 days (v0.2 spec part 5)."""
    counts = {}
    settings = settings_lib.load(project_root)
    week = weekly.measures(log.read(7), settings['missed_window_days'])
    week = {'totals': week['totals'], 'levels': week['levels']}
    root = os.path.join(state.state_root(project_root), 'targets')
    if not os.path.isdir(root):
        return {'stats': counts, 'week': week}
    for folder in sorted(os.listdir(root)):
        for entry in state.read_jsonl(os.path.join(root, folder,
                                                   store_lib.RECORDS)):
            ended = entry.get('ended_by')
            if ended:
                counts[ended] = counts.get(ended, 0) + 1
    return {'stats': counts, 'week': week}


def advance(context, cycle):
    """Runs what the cycle's state calls for; returns (output, code)."""
    context.money_cycle = cycle
    if cycle['state'] == WAITING and cycle['waiting_reason'] == \
            'money_limit' and not context_lib.money_resume(context, cycle):
        return output(context, cycle)
    data = _advance(context, cycle)
    latest = context.store.latest() or cycle
    if context.money_stop:
        context_lib.money_wait(context, latest)
        return output(context, latest)
    return data


def _advance(context, cycle):
    """advance's work, once a money stop is out of the way."""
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
    left = store.read_copy(cycle['cycle'], cycle['round']) or context.work
    if cycle.get('left_hash') == context.work.hash():
        # Unchanged since the cycle left it (the fixer's write-back
        # included): only the rewrite_share measure applies.
        left_text = context.work
    elif cycle.get('left_hash') != left.hash():
        left_text = store.read_fixer_copy(cycle['cycle']) or left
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
    kind_name = cycle['kind']
    kind = kinds.kinds(settings_now).get(kind_name) or cycle['kind_def']
    request_abs, request_name = context.request
    old = cycle['their_words']
    carry = (old if request_abs is None and old.get('source') != 'none'
             else None)
    return start_cycle(context, settings_now, kind_name, kind, request_abs,
                       request_name, carry_request=carry, carry=cycle)


def _fixing(context, cycle):
    """fixing: nothing while a finding is unmarked; the person when only
    contests are left; else the fix and a checking round.

    Returns:
        The cycle the call ends in (a new one when the fix was a rewrite).
    """
    store = context.store
    findings = store.read_list(cycle['cycle'])
    if (causes_lib.enabled(cycle['settings']) and
            store.read_causes(cycle['cycle']) is None and
            any(f['status'] != 'noted' for f in findings)):
        # The synthesizer did not run yet (a stop at the money limit).
        causes_lib.group(context, cycle, findings)
        if context.money_stop:
            return cycle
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
            if causes_lib.enabled(cycle['settings']):
                causes_lib.fix_round(context, cycle, findings)
                return cycle
            if not fixing.run(context, cycle, findings):
                return cycle
            why = _new_work(context, cycle)
            if why:
                cycle = _rewritten(context, cycle, why)
                if cycle['state'] == FINDING:
                    discovery.run(context, cycle)
                return cycle
        elif context.work.hash() == cycle.get('left_hash'):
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
        name = review_id.resolve(project_root, target, cwd)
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
        return output(context_lib.Context(store, store.read_work()), cycle)
    finally:
        state.free_lock(lock)


def recheck(project_root, target, fixed_ids, cwd=None):
    """Rechecks a hand-fixed review (the v0.5 pilot): only "is it fixed?"
    for the named findings and one break check on the diff since the last
    round's copy; never a new discovery, never a rewrite.

    Returns:
        (output, code).

    Raises:
        ReviewError: the pilot off, no cycle in fixing, a fresh fixer, no
            finding named, a named finding that is not open, nothing
            changed, a check that failed, or a held lock.
    """
    try:
        name = review_id.resolve(project_root, target, cwd)
    except ValueError as error:
        raise ReviewError(str(error)) from error
    fixed_ids = list(dict.fromkeys(fixed_ids or []))
    if not fixed_ids:
        raise ReviewError('recheck needs --fixed <finding id>, once per '
                          'finding the hand fix fixes')
    store = store_lib.Store(project_root, name)
    lock = state.take_lock(store.dir)
    if lock is None:
        raise ReviewError(f'{name} is being reviewed by another process')
    try:
        cycle = check_timeout(store, store.latest())
        if cycle is None or cycle['state'] != FIXING:
            raise ReviewError(f'{name} has no cycle in fixing to recheck')
        if not causes_lib.enabled(cycle['settings']):
            raise ReviewError('recheck is part of the v0.5 pilot: set '
                              'pilot_causes to true')
        if cycle['settings']['fixer'] != 'author':
            raise ReviewError(f'{name} has a fresh fixer: recheck is for '
                              'hand fixes (--fixer author)')
        findings = store.read_list(cycle['cycle'])
        live = {f['id'] for f in findings
                if f['status'] in ('open', 'marked_fix')}
        wrong = [one for one in fixed_ids if one not in live]
        if wrong:
            raise ReviewError(f'not an open finding of {name}: '
                              f'{", ".join(wrong)}')
        work = store.read_work()
        if work is None:
            raise ReviewError(f'unreadable work: {", ".join(store.paths())}')
        last = store.read_copy(cycle['cycle'], cycle['round'])
        if last is not None and last.hash() == work.hash():
            raise ReviewError(f'nothing changed since round {cycle["round"]}'
                              '; make the hand fixes first')
        context = context_lib.Context(store, work)
        context.money_cycle = cycle
        before = _where(cycle)
        recheck_lib.run(context, cycle, findings, fixed_ids)
        result = output(context, cycle)
        _notify_move(store, before, result[0])
        return result
    except (ValueError, OSError) as error:
        raise ReviewError(str(error)) from error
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
        name = review_id.resolve(project_root, target, project_root)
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
        if ruling == 'level':
            problem = rule_level(cycle, on, text)
        else:
            problem = states.apply_ruling(
                cycle, findings, on, ruling,
                cycle['settings']['incomplete_limit'])
        if problem:
            raise ReviewError(problem)
        if (ruling == 'new_cycle' and cycle['state'] == FINDING and
                cycle['settings'].get('confirm_level') == 'person'):
            # Every new cycle with confirm_level person waits for the
            # person's level, this one too (it waited for cycle_cap first).
            states.wait(cycle, 'confirm_level', state.now())
        store.append(cycle['cycle'], store_lib.RULINGS,
                     {'target': name, 'on': on, 'ruling': ruling,
                      'text': text, 'session': session, 'time': state.now()})
        store.write_list(cycle['cycle'], findings)
        store.write_cycle(cycle)
        if cycle['state'] in ENDED:
            context_lib.record(store, cycle, {}, ended_by=cycle['ended_by'])
        result = output(context_lib.Context(store, store.read_work()), cycle)
        _notify_move(store, before, result[0])
        return result
    finally:
        state.free_lock(lock)


def rule_level(cycle, on, level):
    """Applies the person's level ruling to a cycle waiting for it (v0.2
    spec part 3): the cycle runs at that level, and round 1 starts at the
    next review.

    Returns:
        None when accepted, else why it was refused.
    """
    if on != 'cycle':
        return f'level is a ruling on the cycle, not on {on}'
    if cycle['state'] != WAITING or cycle['waiting_reason'] != \
            'confirm_level':
        return 'level fits only a cycle waiting for confirm_level'
    if level not in kinds.LEVELS:
        return 'a level ruling is "level light", "level medium" or ' \
               '"level strong"'
    low = cycle.get('level_floor')
    if low and not kinds.level_at_least(level, low):
        return f'{level} is below the floor {low} that level_rules set'
    every = kinds.with_own(kinds.perspectives(cycle['settings']),
                           cycle.get('checks'))
    try:
        levels.apply(cycle, level, every)
    except kinds.KindError as error:
        return str(error)
    cycle['quoting'] = sorted(item for item in kinds.quoting_items(every)
                              if item in cycle['pass_bar']['items'])
    if cycle['their_words'].get('source') == 'none':
        cycle['not_judged'] = [item for item in cycle['pass_bar']['items']
                               if kinds.is_request_item(item)]
    cycle['level_by'] = 'person'
    cycle['settings_hash'] = context_lib.settings_hash(cycle['settings'])
    cycle['state'] = FINDING
    cycle['waiting_reason'] = None
    return None
