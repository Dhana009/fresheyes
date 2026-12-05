"""The v0.5 pilot: findings grouped by cause, and fixed one cause at a time
(v0.5 design.md, parts 5 and 6). Everything here runs only when the setting
pilot_causes is true; with it false the v0.4.1 path runs unchanged.

The synthesizer: after round 1's merge, one fresh process gets the blocking
findings and returns causes, each a one-line cause and its finding ids. Code
checks that every blocking finding is in exactly one cause and gives each
cause its highest grade itself; when the check or the step fails, each
finding becomes its own cause and the report says so. The causes are kept
beside the frozen list (causes.json).

Fixing by cause: the fresh fixer runs once per open cause, causes holding a
Blocker first, each time on the current copy with only that cause's findings.
The fixer sees every file of the work and fixes the cause in all of them.
After each fix, before the next cause: one checker process for that cause
says whether each of its findings is fixed and names any break with the
changed lines that caused it (a break naming lines outside this cause's diff
is a late find); then the person's test command runs in a throwaway copy of
the project. The fix is kept when its own findings are fixed, no break it
caused is a Blocker and the tests pass; a kept fix's other breaks join its
cause as findings and the fixer fixes them at once, one more try. Code
writes a kept fix to the real file only if that file did not change since
the copy. A cause whose fix fails twice, or whose
fix brings the copy back to a state seen before, goes to the cause finder.
The size budget (fixer_growth) holds for the whole round.
"""

import difflib
import os
import shlex
import shutil
import subprocess
import tempfile

from fresheyes import cards
from fresheyes import cause as cause_lib
from fresheyes import constants
from fresheyes import context as context_lib
from fresheyes import files
from fresheyes import fixing
from fresheyes import kinds
from fresheyes import merge
from fresheyes import rewrite
from fresheyes import run as run_lib
from fresheyes import state
from fresheyes import states

# A cause whose fix fails or breaks this many times goes to the cause finder
# (design.md part 6: "a second break, or a second not fixed").
STUCK_AFTER = 2
_EXCERPT = 300


def enabled(settings):
    """Returns whether the pilot runs for a cycle's settings."""
    return bool(settings.get('pilot_causes'))


def _blocking(findings):
    """Returns the findings that block (all but the noted)."""
    return [f for f in findings if f['status'] != 'noted']


def _grade(findings, ids):
    """Returns the highest severity among the findings with these ids."""
    found = [f['severity'] for f in findings if f['id'] in ids]
    return max(found, key=kinds.SEVERITY_ORDER.index) if found else 'Major'


def _entry(number, line, ids, findings):
    """Returns one cause as causes.json keeps it."""
    return {'id': f'cause-{number}', 'cause': line, 'findings': list(ids),
            'grade': _grade(findings, ids), 'failures': 0, 'tries': []}


def _ordered(causes):
    """Returns causes with those holding a Blocker first, else in order."""
    return sorted(causes, key=lambda one: 0 if one['grade'] == 'Blocker'
                  else 1)


def one_per_finding(findings, why):
    """Returns the fallback: each blocking finding its own cause."""
    block = _blocking(findings)
    causes = [_entry(index, f'{f["item"]}: '
                     f'{(f.get("evidence") or "").strip()[:160]}',
                     [f['id']], findings)
              for index, f in enumerate(block, 1)]
    return {'source': 'one_per_finding', 'note': why,
            'causes': _ordered(causes)}


def check_answer(answer, ids):
    """Returns why a synthesizer answer is refused, or None.

    Every blocking finding id must be in exactly one cause, no cause may name
    an id that is not blocking, and every cause needs a line and an id.
    """
    seen = []
    for one in answer.get('causes') or []:
        if not (one.get('cause') or '').strip():
            return 'a cause has no line'
        if not one.get('findings'):
            return f'the cause "{one["cause"]}" has no findings'
        seen.extend(one['findings'])
    unknown = sorted(set(seen) - set(ids))
    if unknown:
        return f'it named findings that are not blocking: {", ".join(unknown)}'
    twice = sorted({one for one in seen if seen.count(one) > 1})
    if twice:
        return f'findings in more than one cause: {", ".join(twice)}'
    missing = [one for one in ids if one not in seen]
    if missing:
        return f'findings in no cause: {", ".join(missing)}'
    return None


def group(context, cycle, findings):
    """Runs the synthesizer on round 1's blocking findings and keeps the
    causes beside the frozen list (or one cause per finding, noted)."""
    store = context.store
    settings = cycle['settings']
    block = _blocking(findings)
    if not block:
        return None
    ids = [f['id'] for f in block]
    texts, pages = cards.step_prompt('synthesizer')
    folder = run_lib.make_run_folder()
    run_lib.copy_work(folder, context.work)
    knowledge = cards.copy_knowledge(folder, pages)
    job = run_lib.Job(
        step='synthesizer', label='synthesizer',
        card=cards.synthesizer(context.work.paths, block, cycle, settings,
                               knowledge),
        schema=context_lib.schema('synthesizer'),
        prompt_file=cards.write_prompt(folder, texts), run_folder=folder)
    outcomes = context_lib.run_jobs(context, [job], settings)
    if outcomes is None and context.money_stop:
        return None  # it runs when the review goes on (controller)
    if outcomes is None:
        why = 'no time left for the synthesizer'
    elif outcomes[0].error:
        why = f'the synthesizer failed: {outcomes[0].error}'
    else:
        why = check_answer(outcomes[0].answer, ids)
    if why:
        record = one_per_finding(findings, why)
        context.notes.append(f'causes: one per finding, because {why}')
    else:
        causes = [_entry(index, one['cause'].strip(), one['findings'],
                         findings)
                  for index, one in enumerate(outcomes[0].answer['causes'],
                                              1)]
        record = {'source': 'synthesizer', 'note': None,
                  'causes': _ordered(causes)}
    store.write_causes(cycle['cycle'], record)
    return record


def causes_of(store, cycle, findings):
    """Returns the cycle's causes, made one per finding when none were kept
    (a cycle started before the pilot was on); every blocking finding not in
    a cause gets its own."""
    record = store.read_causes(cycle['cycle'])
    if record is None:
        record = one_per_finding(findings, 'no causes were kept for this '
                                 'cycle')
    grouped = {one for cause in record['causes'] for one in cause['findings']}
    for finding in _blocking(findings):
        if finding['id'] not in grouped:
            record['causes'].append(_entry(len(record['causes']) + 1,
                                           f'{finding["item"]}: its own '
                                           'cause', [finding['id']],
                                           findings))
    return record


def diff_lines(before, after):
    """Returns {file: lines of after that changed}, a deletion named by the
    line after it, for the text files that differ."""
    found = {}
    for path in after.text_paths():
        old = before.text(path).splitlines()
        new = after.texts[path].splitlines()
        if old == new:
            continue
        lines = set()
        matcher = difflib.SequenceMatcher(a=old, b=new, autojunk=False)
        for tag, _, _, start, end in matcher.get_opcodes():
            if tag in ('replace', 'insert'):
                lines.update(range(start + 1, end + 1))
            elif tag == 'delete':
                lines.update({max(1, start), start + 1})
        found[path] = lines
    return found


def unified(before, after):
    """Returns the unified diff of two copies' text files."""
    out = []
    for path in after.text_paths():
        out.extend(difflib.unified_diff(
            before.text(path).splitlines(True),
            after.texts[path].splitlines(True), f'a/{path}', f'b/{path}'))
    return ''.join(out)


def _test_files(project_root, settings):
    """Returns (globs, files named in the test command): what the test
    command runs, which a fix may not edit."""
    command = settings.get('test_command') or ''
    named = set()
    try:
        words = shlex.split(command)
    except ValueError:
        words = command.split()
    for word in words:
        path = os.path.normpath(word).replace(os.sep, '/')
        if not path.startswith('..') and os.path.isfile(
                os.path.join(project_root, path)):
            named.add(path)
    return list(settings.get('test_paths') or []), named


def test_refusal(project_root, settings, before, after):
    """Returns why a fix is refused for editing the test command's own
    files, or None (also when there is no test command)."""
    if not settings.get('test_command'):
        return None
    globs, named = _test_files(project_root, settings)
    edited = [path for path in after.paths
              if after.file_hash(path) != before.file_hash(path)]
    # A work file the command names is the work under test, not one of the
    # command's own files (design.md part 6: what the fixed work file does
    # when tested is not locked).
    bad = [path for path in edited if kinds.matches(path, globs) or
           (path in named and path not in before.paths)]
    if bad:
        return (f'the fix edits {", ".join(bad)}, a file the test command '
                'runs; refused')
    return None


def run_tests(project_root, settings, work):
    """Runs the test command in a throwaway copy of the project with the
    work's files laid over it; never in the real project.

    Returns:
        None when it passed or there is no test command, else why it is a
        break (a failure) or could not test (past its time limit).
    """
    command = settings.get('test_command')
    if not command:
        return None
    limit = settings.get('test_timeout_s') or 600
    folder = tempfile.mkdtemp(prefix='fresheyes-test-')
    try:
        copy = os.path.join(folder, 'project')
        shutil.copytree(project_root, copy, symlinks=True,
                        ignore=shutil.ignore_patterns(constants.STATE_DIR))
        files.write(copy, work)
        process = subprocess.Popen(  # pylint: disable=consider-using-with
            command, shell=True, cwd=copy, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, encoding='utf-8', errors='replace',
            start_new_session=True)
        try:
            output, _ = process.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            run_lib.kill_group(process)
            process.communicate()
            return (f'could not test: the test command ran past {limit} '
                    'seconds')
        finally:
            run_lib.kill_group(process)
    except OSError as error:
        return f'could not test: {error}'
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if process.returncode != 0:
        tail = (output or '').strip()[-_EXCERPT:] or 'no output'
        return (f'the test command failed (exit {process.returncode}): '
                f'{tail}')
    return None


def _write_back(store, cycle, before, after):
    """Writes a kept fix to the real files, only those it changed and only
    if each still equals the copy the fix started from.

    Returns:
        The files that changed since the copy (nothing written), or [].
    """
    now = store.read_work()
    due = [path for path in after.paths
           if after.file_hash(path) != before.file_hash(path)]
    if now is None:
        return due
    moved = [path for path in due
             if now.file_hash(path) != before.file_hash(path)]
    if moved:
        return moved
    store.write_work(after, only=due)
    now = store.read_work()
    if now is not None:
        cycle['left_hash'] = now.hash()
    return []


def _fixer_job(store, cycle, one, marked, copy, budget):
    """Returns (the fixer's job for one cause, its folder snapshot)."""
    settings = cycle['settings']
    paths = copy.text_paths()
    texts, pages = cards.step_prompt('fixer')
    folder = run_lib.make_run_folder()
    run_lib.copy_work(folder, copy)
    knowledge = cards.copy_knowledge(folder, pages)
    before = fixing._snapshot(folder, set(paths) | {'scope.json'})  # pylint: disable=protected-access
    card = cards.fixer(paths, marked, cycle, settings, knowledge, budget,
                       fixing.proposals_for(store, cycle,
                                            {f['id'] for f in marked}))
    card['cause'] = one['cause']
    card['work_files'] = list(copy.paths)
    card['fix_the_class'] = (
        'Fix the cause, not one line: update every place, in every file of '
        'the work (work_files), that mentions what you change, so the files '
        'stay in step. stop.max_lines holds for each file.')
    card['previous_tries'] = [t['why'] for t in one['tries']
                              if not t.get('kept')]
    job = run_lib.Job(
        step='fixer', edit_paths=tuple(paths), label=f'fixer-{one["id"]}',
        edit_texts={path: copy.texts[path] for path in paths}, card=card,
        schema=context_lib.schema('fixer'),
        prompt_file=cards.write_prompt(folder, texts), run_folder=folder)
    return job, before


def _excerpt(text, centre, context):
    """Returns numbered lines of a text around one line."""
    lines = text.splitlines()
    low = max(1, centre - context)
    high = min(len(lines), max(centre, 1) + context)
    return [f'  {n:>5} | {lines[n - 1]}' for n in range(low, high + 1)]


def finding_excerpts(before, after, findings, context):
    """Returns findings.md: for each finding, the lines it quotes before the
    fix and the same place after it, with context lines, never whole
    files."""
    out = ['# The lines each finding quotes', '',
           'Before the fix and after it, with the lines around them. Numbers '
           "are each file's own line numbers.", '']
    for finding in findings:
        path = (finding.get('location') or {}).get('file') or (
            before.text_paths() or [''])[0]
        out += [f'## {finding["id"]} in {path}', '']
        if path not in before.texts or path not in after.texts:
            out += ['(not text: not shown)', '']
            continue
        line = rewrite._finding_line(finding, merge.Work(before.texts[path]))  # pylint: disable=protected-access
        out += ['Before the fix:'] + _excerpt(before.texts[path], line,
                                             context) + ['']
        quote = finding.get('quote')
        found = merge.Work(after.texts[path]).quote_lines(quote) if quote \
            else []
        if found:
            centre = min(found, key=lambda one: abs(one - line))
            out += ['After the fix (its quote is still there):']
        else:
            centre = line
            out += ['After the fix, the same place:']
        out += _excerpt(after.texts[path], centre, context) + ['']
    return '\n'.join(out).rstrip('\n') + '\n'


def _check_job(cycle, one, marked, copy, new):
    """Returns the cause's one checker job: "is each finding fixed?" and
    "did this change break anything?" on one card, with changes.md (the
    changed hunks and the lines around them) and findings.md (the lines
    each finding quotes), never the whole files."""
    settings = cycle['settings']
    lines = settings['break_context_lines']
    text, _, _ = cards.changes(copy, new, lines)
    texts, pages = cards.step_prompt('cause_checker')
    folder = run_lib.make_run_folder()
    run_lib.copy_text(folder, 'changes.md', text)
    run_lib.copy_text(folder, 'findings.md',
                      finding_excerpts(copy, new, marked, lines))
    knowledge = cards.copy_knowledge(folder, pages)
    return run_lib.Job(
        step='cause_checker', label=f'check-{one["id"]}',
        card=cards.cause_checker(new.paths, one['cause'], marked, cycle,
                                 settings, knowledge),
        schema=context_lib.schema('cause_checker'),
        prompt_file=cards.write_prompt(folder, texts), run_folder=folder)


def apply_break(context, cycle, findings, answer, current, lines, number,
                result):
    """Files each break the checker names as a break of this cause's fix
    (its named lines all in this cause's diff, at or above the pass bar) or
    a late find.

    Returns:
        The breaks accepted, as findings with ids (not yet in the list).
    """
    settings = cycle['settings']
    where = merge.Where(current)
    live = [f for f in findings if f['status'] in states.LIVE]
    blocking = cycle['pass_bar']['blocking']
    request = merge.asked(cycle)
    breaks = []
    for raw in answer['breaks']:
        named = raw.get('caused_by') or []
        finding, why = merge.check(
            {k: v for k, v in raw.items() if k != 'caused_by'},
            raw.get('item'), where, cycle['pass_bar']['items'],
            settings['break_context_lines'], request)
        if finding is None:
            context.dropped.append({'run': 'cause-check',
                                    'item': raw.get('item'), 'why': why})
            continue
        if any(merge.same(finding, other) for other in live):
            context.dropped.append({'run': 'cause-check',
                                    'item': finding['item'],
                                    'why': 'it repeats an open finding'})
            continue
        spots = [(merge.file_of({'location': spot}, current.paths),
                  spot.get('line')) for spot in named]
        ours = bool(spots) and all(path in lines and line in lines[path]
                                   for path, line in spots)
        if ours and kinds.at_or_above(finding['severity'], blocking):
            result['breaks_seen'] = result.get('breaks_seen', 0) + 1
            ident = (f'c{cycle["cycle"]}-r{number}-break-'
                     f'{result["breaks_seen"]}')
            breaks.append(dict(finding, id=ident, caused_by=named))
        else:
            count = sum(1 for late in cycle['late']
                        if late.get('round') == number)
            ident = f'c{cycle["cycle"]}-r{number}-late-{count + 1}'
            cycle['late'].append(dict(finding, id=ident, round=number,
                                      caused_by=named))
            result['late_finds'].append(ident)
    return breaks


def _try_cause(context, cycle, findings, one, marked, copy, budget, seen,
               number, result):
    """Fixes one cause on the copy and checks it in one checker process.

    Returns:
        {"kept", "copy", "why", "repeated", "breaks"}, or None when the
        hook's time budget had no room (the round is then incomplete). A
        fix is kept when its own findings are fixed, no break it caused is
        a Blocker and the test command passes; its other breaks come back
        in "breaks".
    """
    store = context.store
    fail = {'kept': False, 'copy': copy, 'repeated': False, 'breaks': []}
    pending = cycle.get('pending_fix') or {}
    new = None
    if pending.get('cause') == one['id'] and pending.get('from') == \
            copy.hash():
        # The fixer ran before a stop at the money limit: not run again.
        new = store.read_pending_fix(cycle['cycle'])
    if new is None:
        new = _run_fixer(context, cycle, one, marked, copy, budget, result)
        if new is None:
            return None
        if isinstance(new, str):
            return dict(fail, why=new)
        store.save_pending_fix(cycle['cycle'], new)
        cycle['pending_fix'] = {'cause': one['id'], 'from': copy.hash()}
        store.write_cycle(cycle)
    checked = _check_fix(context, cycle, findings, one, marked, copy, new,
                         seen, number, result)
    if checked is not None:
        cycle.pop('pending_fix', None)
    return checked


def _run_fixer(context, cycle, one, marked, copy, budget, result):
    """Runs the fixer of one cause on the copy.

    Returns:
        The fixer's copy (files.Work), why it is refused (a string), or
        None when no step could start (time or money).
    """
    store = context.store
    settings = cycle['settings']
    job, before = _fixer_job(store, cycle, one, marked, copy, budget)
    kept = {}
    paths = copy.text_paths()
    skip = set(paths) | {'scope.json'}

    def keep(outcomes):
        del outcomes  # read from the folder only
        kept['copies'] = {path: state.read_text(os.path.join(
            job.run_folder, *path.split('/'))) for path in paths}
        kept['others'] = fixing._snapshot(job.run_folder, skip)  # pylint: disable=protected-access

    outcomes = context_lib.run_jobs(context, [job], settings, keep)
    if outcomes is None:
        return None
    out = outcomes[0]
    result['tokens'] += out.tokens
    if out.error:
        return f'the fixer failed: {out.error}'
    problem, _ = fixing._check_copies(kept, before, budget)  # pylint: disable=protected-access
    if problem:
        return problem
    for answer in out.answer['results']:
        context.changes.append(f'{one["id"]} {answer["finding"]}: '
                               f'{answer["done"]}: {answer["what"]}')
    return copy.with_texts(kept['copies'])


def _check_fix(context, cycle, findings, one, marked, copy, new, seen,
               number, result):
    """Checks one cause's fix: a repeated state, the test files, the one
    checker process and the test command.

    Returns:
        As _try_cause, or None when the checker could not start.
    """
    store = context.store
    settings = cycle['settings']
    fail = {'kept': False, 'copy': copy, 'repeated': False, 'breaks': []}
    if new.hash() in seen:
        return dict(fail, copy=new, repeated=True,
                    why='the fix brought the copy back to a state seen '
                        'before')
    refused = test_refusal(store.project_root, settings, copy, new)
    if refused:
        return dict(fail, copy=new, why=refused)
    check = _check_job(cycle, one, marked, copy, new)
    outcomes = context_lib.run_jobs(context, [check], settings)
    if outcomes is None:
        return None
    result['tokens'] += outcomes[0].tokens
    if outcomes[0].error:
        return dict(fail, copy=new, why=f'{check.label}: '
                                        f'{outcomes[0].error}')
    answer = outcomes[0].answer
    said = {r['finding']: r for r in answer['results']}
    not_fixed = [f['id'] for f in marked
                 if (said.get(f['id']) or {}).get('result') != 'fixed']
    for finding in marked:
        finding['last_check'] = (said.get(finding['id']) or {}).get(
            'evidence', 'no answer for this finding')
    breaks = apply_break(context, cycle, findings, answer, new,
                         diff_lines(copy, new), number, result)
    reasons = []
    if not_fixed:
        reasons.append(f'not fixed: {", ".join(not_fixed)}')
    blockers = [b for b in breaks if b['severity'] == 'Blocker']
    if blockers:
        reasons.append('it broke (Blocker): ' + '; '.join(
            f'{b["item"]} line {b["location"].get("line")}: '
            f'{b.get("evidence", "")}' for b in blockers))
    tested = run_tests(store.project_root, settings, new)
    if tested:
        reasons.append(tested)
    return {'kept': not reasons, 'copy': new, 'why': '; '.join(reasons),
            'repeated': False, 'breaks': [] if reasons else breaks}


def _join(findings, by_id, one, breaks, number, status):
    """Adds a kept fix's breaks to the list as findings of its cause, like
    v0.4.1's change findings; returns their ids."""
    ids = []
    for found in breaks:
        entry = {'id': found['id'], 'item': found['item'],
                 'severity': found['severity'], 'quote': found.get('quote'),
                 'absence': found.get('absence'),
                 'asked_quote': found.get('asked_quote'),
                 'location': found['location'],
                 'evidence': found.get('evidence', ''),
                 'caused_by': found.get('caused_by'), 'found_by': 1,
                 'status': status, 'failed_repairs': 0, 'round': number,
                 'cause': one['id']}
        findings.append(entry)
        by_id[entry['id']] = entry
        one['findings'].append(entry['id'])
        ids.append(entry['id'])
    return ids


def fix_round(context, cycle, findings):
    """One round of fixing by cause: one pass over the open causes, then the
    end of the round as a checking round ends it. A kept fix whose check
    names breaks gets one more try at once, on those breaks."""
    store = context.store
    settings = cycle['settings']
    number = cycle['round'] + 1
    record = causes_of(store, cycle, findings)
    start = context.reread()
    cycle['reached_checking'] = True
    budget = cards.fixer_budgets(start, settings, cycle.get('more_room', 0))
    seen = list(cycle.get('copy_hashes') or [])
    if start.hash() not in seen:
        seen.append(start.hash())
    by_id = {f['id']: f for f in findings}
    result = {'fixed': [], 'not_fixed': [], 'change_findings': [],
              'late_finds': [], 'tokens': 0}
    stuck = []
    copy = start

    def save():
        store.write_causes(cycle['cycle'], record)
        store.write_list(cycle['cycle'], findings)
        store.write_cycle(cycle)

    for one in _ordered(record['causes']):
        marked = [by_id[i] for i in one['findings']
                  if i in by_id and by_id[i]['status'] == 'marked_fix']
        follow_up = False
        while marked:
            tried = _try_cause(context, cycle, findings, one, marked, copy,
                               budget, seen, number, result)
            if tried is None:
                save()
                context_lib.incomplete(context, cycle, states.FIXING,
                                       ['no time left to fix by cause'],
                                       result['tokens'])
                return
            ids = [f['id'] for f in marked]
            marked = []
            if not tried['kept']:
                store.save_attempt(cycle['cycle'], one['id'],
                                   len(one['tries']) + 1, tried['copy'],
                                   unified(copy, tried['copy']))
                for finding in by_id.values():
                    if finding['id'] in ids:
                        finding['status'] = 'open'
                        finding['failed_repairs'] = finding.get(
                            'failed_repairs', 0) + 1
                        finding.setdefault('tried_rounds', []).append(number)
                result['not_fixed'].extend(ids)
                one['failures'] += 1
                one['tries'].append({'round': number, 'kept': False,
                                     'why': tried['why']})
                context.notes.append(f'{one["id"]} not kept: '
                                     f'{tried["why"]}')
                if tried['repeated'] or one['failures'] >= STUCK_AFTER:
                    stuck.append(one)
                break
            moved = _write_back(store, cycle, copy, tried['copy'])
            if moved:
                note = (f'file_changed: {", ".join(moved)} changed while '
                        f'{one["id"]} was fixed on its copy; the fix was not '
                        'written and the round stops here')
                cycle.setdefault('file_changed', []).append(note)
                context.notes.append(note)
                one['tries'].append({'round': number, 'kept': False,
                                     'why': 'file_changed'})
                save()
                context_lib.record(store, cycle, result)
                return
            store.write_file(cycle['cycle'],
                             f'fixes/r{number}-{one["id"]}-'
                             f'{len(one["tries"]) + 1}.diff',
                             unified(copy, tried['copy']))
            copy = tried['copy']
            seen.append(copy.hash())
            for finding in by_id.values():
                if finding['id'] in ids:
                    finding['status'] = 'fixed'
            result['fixed'].extend(ids)
            entry = {'round': number, 'kept': True}
            if tried['breaks']:
                one['failures'] += 1
                again = not follow_up and one['failures'] < STUCK_AFTER
                joined = _join(findings, by_id, one, tried['breaks'], number,
                               'marked_fix' if again else 'open')
                result['change_findings'].extend(joined)
                entry['breaks'] = joined
                context.notes.append(f'{one["id"]} kept, and it broke '
                                     f'{", ".join(joined)}: ' +
                                     ('fixed again at once' if again else
                                      'left open'))
                if again:
                    follow_up = True
                    marked = [by_id[i] for i in joined]
                elif one['failures'] >= STUCK_AFTER:
                    stuck.append(one)
            one['tries'].append(entry)
            save()
        save()
    cycle['copy_hashes'] = seen
    if stuck:
        cause_lib.run_for_causes(context, cycle, stuck, by_id)
    store.save_copy(cycle['cycle'], number, copy)
    cycle['round'] = number
    cycle['last_round'] = number
    cycle['incomplete_tries'] = 0
    cycle['resume'] = None
    states.end_of_round(cycle, findings, state.now())
    now = store.read_work()
    cycle['left_hash'] = (now or copy).hash()
    save()
    result['failed_repairs'] = {i: by_id[i].get('failed_repairs', 0)
                                for i in result['not_fixed']}
    context_lib.record(store, cycle, result, ended_by=cycle.get('ended_by'))


def add_own_causes(store, cycle, findings, ids):
    """Gives each new finding (a break of a hand fix) its own cause."""
    record = store.read_causes(cycle['cycle'])
    if record is None or not ids:
        return
    for finding in findings:
        if finding['id'] in ids:
            record['causes'].append(_entry(
                len(record['causes']) + 1,
                f'{finding["item"]}: broken by a hand fix', [finding['id']],
                findings))
    store.write_causes(cycle['cycle'], record)
