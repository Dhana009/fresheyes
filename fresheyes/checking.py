"""A checking round: "is it fixed?" and "did the fix break anything?".

Fix checkers: the findings marked fix, split into at most max_runs - 1
groups, one process per group, each seeing its findings and both round
copies. One break checker sees only changes.md (the changed lines with
break_context_lines around each) and the pass bar, not the list. Then code
applies the answers: fixed is final; not_fixed counts a failed repair; a
break finding on a changed line at or above pass_blocking joins the list as a
change finding; anything else it reports is a late find (spec.md, Formats).
"""

from fresheyes import cards
from fresheyes import context as context_lib
from fresheyes import kinds
from fresheyes import merge
from fresheyes import run as run_lib
from fresheyes import state
from fresheyes import states


def groups(findings, most):
    """Splits findings into at most most groups, in order."""
    most = max(1, most)
    count = min(len(findings), most)
    if count == 0:
        return []
    size, extra = divmod(len(findings), count)
    out = []
    start = 0
    for index in range(count):
        end = start + size + (1 if index < extra else 0)
        out.append(findings[start:end])
        start = end
    return out


def _fix_jobs(cycle, marked, previous, current):
    """Returns the fix checkers' jobs."""
    settings = cycle['settings']
    texts, pages = cards.step_prompt('fix_checker')
    jobs = []
    for number, group in enumerate(groups(marked, settings['max_runs'] - 1),
                                   1):
        folder = run_lib.make_run_folder()
        run_lib.copy_work(folder, previous, 'previous/')
        run_lib.copy_work(folder, current, 'current/')
        knowledge = cards.copy_knowledge(folder, pages)
        jobs.append(run_lib.Job(
            step='fix_checker', label=f'fix-check-{number}',
            card=cards.fix_checker(current.paths, group, cycle, settings,
                                   knowledge),
            schema=context_lib.schema('fix_checker'),
            prompt_file=cards.write_prompt(folder, texts),
            run_folder=folder))
    return jobs


def _break_job(context, cycle, text):
    """Returns the break checker's job, given changes.md's text."""
    settings = cycle['settings']
    texts, pages = cards.step_prompt('break_checker')
    folder = run_lib.make_run_folder()
    run_lib.copy_text(folder, 'changes.md', text)
    knowledge = cards.copy_knowledge(folder, pages)
    return run_lib.Job(
        step='break_checker', label='break-check',
        card=cards.break_checker(context.work.paths, cycle, settings,
                                 knowledge),
        schema=context_lib.schema('break_checker'),
        prompt_file=cards.write_prompt(folder, texts), run_folder=folder)


def run(context, cycle, findings, cause_step=None):
    """Runs one checking round and decides the next state.

    Args:
        context: The Context.
        cycle: The cycle, in fixing with the fix made.
        findings: Its list.
        cause_step: Called with (context, cycle, findings) at step 2 of the
            end of the round (the cause finder), or None.
    """
    store = context.store
    settings = cycle['settings']
    current = context.reread()
    previous = store.read_copy(cycle['cycle'], cycle['round']) or current
    number = cycle['round'] + 1
    cycle['reached_checking'] = True
    cycle['state'] = states.CHECKING
    store.save_copy(cycle['cycle'], number, current)
    marked = [f for f in findings if f['status'] == 'marked_fix']
    jobs = _fix_jobs(cycle, marked, previous, current)
    text, changed, shown = cards.changes(previous, current,
                                         settings['break_context_lines'])
    if changed:
        jobs.append(_break_job(context, cycle, text))
    outcomes = context_lib.run_jobs(context, jobs, settings, cycle=cycle,
                                    phase=states.CHECKING)
    if outcomes is None:
        context_lib.incomplete(context, cycle, states.CHECKING,
                               ['no time left for the checks'])
        return
    tokens = sum(out.tokens for out in outcomes) + cycle.pop(
        'fixer_tokens', 0)
    failed = [f'{job.label}: {out.error}' for job, out in
              zip(jobs, outcomes) if out.error]
    if failed:
        context_lib.incomplete(context, cycle, states.CHECKING, failed,
                               tokens)
        return
    cycle['round'] = number
    cycle['last_round'] = number
    cycle['incomplete_tries'] = 0
    cycle['resume'] = None
    fixed, not_fixed = _apply_fix_checks(jobs, outcomes, marked, number)
    change_ids, late_ids = [], []
    for job, out in zip(jobs, outcomes):
        if job.step == 'break_checker':
            change_ids, late_ids = _apply_break(context, cycle, findings,
                                                out.answer, current, changed,
                                                shown)
    if cause_step is not None:
        cause_step(context, cycle, findings)
    states.end_of_round(cycle, findings, state.now())
    cycle['left_hash'] = current.hash()
    store.write_list(cycle['cycle'], findings)
    store.write_cycle(cycle)
    context_lib.record(store, cycle, {
        'fixed': fixed, 'not_fixed': not_fixed,
        'failed_repairs': {f['id']: f['failed_repairs'] for f in findings
                           if f['id'] in not_fixed},
        'change_findings': change_ids, 'late_finds': late_ids,
        'tokens': tokens}, ended_by=cycle.get('ended_by'))


def _apply_fix_checks(jobs, outcomes, marked, number):
    """Marks each checked finding fixed or open with one more failed repair.

    Returns:
        (fixed ids, not fixed ids).
    """
    said = {}
    for job, out in zip(jobs, outcomes):
        if job.step != 'fix_checker':
            continue
        mine = {f['id'] for f in job.card['findings']}
        for result in out.answer['results']:
            if result['finding'] in mine:
                said[result['finding']] = result
    fixed, not_fixed = [], []
    for finding in marked:
        result = said.get(finding['id'])
        if result is not None and result['result'] == 'fixed':
            finding['status'] = 'fixed'
            fixed.append(finding['id'])
        else:
            finding['status'] = 'open'
            finding['failed_repairs'] = finding.get('failed_repairs', 0) + 1
            finding.setdefault('tried_rounds', []).append(number)
            finding['last_check'] = (result or {}).get(
                'evidence', 'no answer for this finding')
            not_fixed.append(finding['id'])
    return fixed, not_fixed


def _apply_break(context, cycle, findings, answer, current, changed, shown):
    """Checks the break checker's findings and files each as a change
    finding or a late find.

    Returns:
        (change finding ids, late find ids).
    """
    settings = cycle['settings']
    where = merge.Where(current)
    live = [f for f in findings if f['status'] in states.LIVE]
    blocking = cycle['pass_bar']['blocking']
    number = cycle['round']
    change_ids, late_ids = [], []
    request = merge.asked(cycle)
    for raw in answer['findings']:
        finding, why = merge.check(raw, raw.get('item'), where,
                                   cycle['pass_bar']['items'],
                                   settings['break_context_lines'], request)
        if finding is None:
            context.dropped.append({'run': 'break-check',
                                    'item': raw.get('item'), 'why': why})
            continue
        path = finding['location']['file']
        line = finding['location']['line']
        file_shown = shown.get(path, set())
        file_changed = changed.get(path, set())
        on_shown = path in shown and (
            line is None or line in file_shown or
            (finding.get('absence') and (line + 1) in file_shown))
        if not on_shown:
            context.dropped.append({'run': 'break-check',
                                    'item': finding['item'],
                                    'why': 'it is outside changes.md'})
            continue
        if any(merge.same(finding, other) for other in live):
            context.dropped.append({'run': 'break-check',
                                    'item': finding['item'],
                                    'why': 'it repeats an open finding'})
            continue
        # The break checker sees no file that is not text (changes.md names
        # it, not its content): a finding there is a late find at most.
        on_changed = path in changed and path not in where.binary and (
            line in file_changed or
            (finding.get('absence') and (line + 1) in file_changed))
        if on_changed and kinds.at_or_above(finding['severity'], blocking):
            ident = (f'c{cycle["cycle"]}-r{number}-break-'
                     f'{len(change_ids) + 1}')
            entry = {'id': ident, 'item': finding['item'],
                     'severity': finding['severity'],
                     'quote': finding.get('quote'),
                     'absence': finding.get('absence'),
                     'asked_quote': finding.get('asked_quote'),
                     'location': finding['location'],
                     'evidence': finding.get('evidence', ''),
                     'found_by': 1, 'status': 'open', 'failed_repairs': 0,
                     'round': number}
            findings.append(entry)
            live.append(entry)
            change_ids.append(ident)
        else:
            ident = f'c{cycle["cycle"]}-r{number}-late-{len(late_ids) + 1}'
            cycle['late'].append(dict(finding, id=ident, round=number))
            late_ids.append(ident)
    return change_ids, late_ids
