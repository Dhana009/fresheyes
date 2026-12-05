"""Recheck after hand fixes (the v0.5 pilot; design.md part 6, Recheck).

For a review whose fixer is author: the author fixes by hand and names the
findings fixed. Code takes the diff between the review's last round copy and
the real files now; it asks only "is it fixed?" for the named findings and
runs one break check on the diff. It never starts a discovery and never
counts the change as a rewrite, however large. A diff hunk not near any
named finding (same file, within break_context_lines of its line) is new
work, listed in the report and never blocking: a break found on it is a late
find. The round, state and report move as after a normal checking round.
"""

import difflib

from fresheyes import cards
from fresheyes import cause
from fresheyes import causes as causes_lib
from fresheyes import checking
from fresheyes import context as context_lib
from fresheyes import merge
from fresheyes import rewrite
from fresheyes import state
from fresheyes import states


def split_hunks(previous, current, named, context):
    """Splits the diff into hunks near a named finding and new work.

    Args:
        previous: The last round's copy (files.Work).
        current: The work now.
        named: The findings the author says are fixed.
        context: break_context_lines.

    Returns:
        ({file: lines of current in hunks near a named finding},
         [one line per hunk of new work]).
    """
    near, new_work = {}, []
    for path in current.paths:
        if previous.file_hash(path) == current.file_hash(path):
            continue
        mine = [f for f in named
                if (f.get('location') or {}).get('file', path) == path]
        if path not in previous.texts or path not in current.texts:
            if mine:
                near[path] = set()
            else:
                new_work.append(f'{path}: changed, not text')
            continue
        old = previous.texts[path].splitlines()
        new = current.texts[path].splitlines()
        where = merge.Work(previous.texts[path])
        anchors = [rewrite._finding_line(f, where) for f in mine]  # pylint: disable=protected-access
        matcher = difflib.SequenceMatcher(a=old, b=new, autojunk=False)
        for tag, low, high, start, end in matcher.get_opcodes():
            if tag == 'equal':
                continue
            touched = range(low + 1, high + 1) if high > low else [max(1,
                                                                        low)]
            lines = set(range(start + 1, end + 1)) or {max(1, start),
                                                       start + 1}
            if any(abs(line - anchor) <= context for line in touched
                   for anchor in anchors):
                near.setdefault(path, set()).update(lines)
            elif end > start:
                new_work.append(f'{path} lines {start + 1}-{end}')
            else:
                new_work.append(f'{path}: lines {low + 1}-{high} of the last '
                                'round deleted')
    return near, new_work


def run(context, cycle, findings, fixed_ids):
    """Runs the recheck: fix checks for the named findings, one break check
    on the diff, then the end of the round.

    Raises:
        ValueError: a check failed to answer (nothing is changed).
    """
    store = context.store
    settings = cycle['settings']
    previous = store.read_copy(cycle['cycle'], cycle['round']) or \
        context.work
    current = context.reread()
    named = [f for f in findings if f['id'] in fixed_ids]
    ctx = settings['break_context_lines']
    near, new_work = split_hunks(previous, current, named, ctx)
    jobs = checking._fix_jobs(cycle, named, previous, current)  # pylint: disable=protected-access
    text, changed, shown = cards.changes(previous, current, ctx)
    if changed:
        jobs.append(checking._break_job(context, cycle, text))  # pylint: disable=protected-access
    outcomes = context_lib.run_jobs(context, jobs, settings)
    if outcomes is None:
        if context.money_stop:
            raise ValueError('the money limit is reached; raise '
                             'money_limit_usd to recheck')
        raise ValueError('no time left for the recheck')
    failed = [f'{job.label}: {out.error}' for job, out in
              zip(jobs, outcomes) if out.error]
    if failed:
        raise ValueError('the recheck could not finish: ' + '; '.join(failed))
    number = cycle['round'] + 1
    store.save_copy(cycle['cycle'], number, current)
    cycle['reached_checking'] = True
    cycle['round'] = number
    cycle['last_round'] = number
    cycle['incomplete_tries'] = 0
    cycle['resume'] = None
    for finding in named:
        finding['status'] = 'marked_fix'
    fixed, not_fixed = checking._apply_fix_checks(jobs, outcomes, named,  # pylint: disable=protected-access
                                                  number)
    change_ids, late_ids = [], []
    for job, out in zip(jobs, outcomes):
        if job.step == 'break_checker':
            change_ids, late_ids = checking._apply_break(  # pylint: disable=protected-access
                context, cycle, findings, out.answer, current, near, shown)
    causes_lib.add_own_causes(store, cycle, findings, change_ids)
    cause.run(context, cycle, findings)
    cycle['new_work'] = new_work
    states.end_of_round(cycle, findings, state.now())
    cycle['left_hash'] = current.hash()
    store.write_list(cycle['cycle'], findings)
    store.write_cycle(cycle)
    context_lib.record(store, cycle, {
        'fixed': fixed, 'not_fixed': not_fixed,
        'failed_repairs': {f['id']: f['failed_repairs'] for f in findings
                           if f['id'] in not_fixed},
        'change_findings': change_ids, 'late_finds': late_ids,
        'recheck': True, 'new_work': new_work},
        ended_by=cycle.get('ended_by'))
