"""The cause finder: a repair that failed repeat_limit times goes back to its
cause (spec.md, States step 2; design.md step 4).

For each finding that has just reached repeat_limit failed repairs, a fresh
cause finder runs inside the same round. It gets the finding, each try's copy
and what changed in it, and the work's stated assumptions, and names the one
assumption that makes the repairs fail. Its proposal goes on the next fixer's
card, into the report and into the command output (with fixer author, the
author's input for its next fix); a failed cause finder is noted and the
cycle goes on. Either way the finding stays open with its count back at 0.
"""

import difflib
import os

from fresheyes import cards
from fresheyes import context as context_lib
from fresheyes import request as request_lib
from fresheyes import run as run_lib
from fresheyes import state
from fresheyes import store as store_lib


def _tries(store, cycle, finding, folder):
    """Copies each try's copy of the finding's file, and its diff when the
    file is text, into a run folder.

    Returns:
        [{"round", "copy", "diff"}] with run-folder paths ("diff" None for a
        file that is not text).
    """
    path = (finding.get('location') or {}).get('file') or store.paths()[0]
    tries = []
    for number in finding.get('tried_rounds', []):
        now = store.read_copy(cycle['cycle'], number)
        then = store.read_copy(cycle['cycle'], number - 1)
        copy = f'tries/round-{number}/{path}'
        if now is not None and path in now.binary:
            state.write_bytes(os.path.join(folder, *copy.split('/')),
                              now.binary[path])
            tries.append({'round': number, 'copy': copy, 'diff': None})
            continue
        text = now.text(path) if now is not None else ''
        before = then.text(path) if then is not None else ''
        diff = f'tries/round-{number}.diff'
        run_lib.copy_text(folder, copy, text)
        run_lib.copy_text(folder, diff, ''.join(difflib.unified_diff(
            before.splitlines(True), text.splitlines(True),
            f'round-{number - 1}', f'round-{number}')) or '(no change)\n')
        tries.append({'round': number, 'copy': copy, 'diff': diff})
    return tries


def _assumptions(context, cycle):
    """Returns the work's stated assumptions, or 'none stated'."""
    heading = cycle['kind_def'].get('assumptions_from')
    return next((found for found in (
        request_lib.section(context.work.texts[path], heading)
        for path in context.work.text_paths()) if found), None) or \
        'none stated'


def _record(context, cycle, finding_id, answer, cause_id=None):
    """Keeps one cause proposal: in proposals.jsonl, for the next fixer's
    card, the report and the command output."""
    cycle['proposal_count'] = cycle.get('proposal_count', 0) + 1
    entry = {'finding': finding_id,
             'proposal': f'c{cycle["cycle"]}-cause-'
                         f'{cycle["proposal_count"]}',
             'assumption': answer['assumption'],
             'evidence': answer['evidence'],
             'round': cycle['round'], 'time': state.now()}
    if cause_id:
        entry['cause'] = cause_id
    context.store.append(cycle['cycle'], store_lib.PROPOSALS, entry)
    context.proposals.append({key: entry[key] for key in
                              ('finding', 'proposal', 'assumption',
                               'evidence')})


def _cause_tries(store, cycle, one, folder):
    """Copies each kept-aside try of one cause (the v0.5 pilot) into a run
    folder; returns [{"round", "copy", "diff"}] with run-folder paths."""
    tries = []
    for attempt in range(1, len(one['tries']) + 1):
        copy, diff = store.read_attempt(cycle['cycle'], one['id'], attempt)
        if copy is None:
            continue
        base = f'tries/{one["id"]}-{attempt}'
        for path in copy.text_paths():
            run_lib.copy_text(folder, f'{base}/{path}', copy.texts[path])
        run_lib.copy_text(folder, f'{base}.diff', diff or '(no change)\n')
        tries.append({'round': one['tries'][attempt - 1].get('round'),
                      'copy': f'{base}/{copy.text_paths()[0]}'
                              if copy.text_paths() else base,
                      'diff': f'{base}.diff'})
    return tries


def run_for_causes(context, cycle, stuck, by_id):
    """Runs a cause finder for each cause whose fix failed or broke twice,
    or brought the copy back to an earlier state (the v0.5 pilot). The card
    holds the cause line and its findings; the cause's count goes back to 0
    whether it answers or not."""
    store = context.store
    settings = cycle['settings']
    assumptions = _assumptions(context, cycle)
    texts, pages = cards.step_prompt('cause_finder')
    jobs = []
    for one in stuck:
        folder = run_lib.make_run_folder()
        tries = _cause_tries(store, cycle, one, folder)
        knowledge = cards.copy_knowledge(folder, pages)
        mine = [by_id[i] for i in one['findings'] if i in by_id]
        card = cards.cause_finder(store.target, mine[0], tries, assumptions,
                                  cycle, settings, knowledge)
        card['cause'] = one['cause']
        card['cause_findings'] = [cards.shown(f) for f in mine]
        jobs.append(run_lib.Job(
            step='cause_finder', label=f'cause-{one["id"]}', card=card,
            schema=context_lib.schema('cause_finder'),
            prompt_file=cards.write_prompt(folder, texts),
            run_folder=folder))
    outcomes = context_lib.run_jobs(context, jobs, settings)
    for one, outcome in zip(stuck, outcomes or [None] * len(stuck)):
        one['failures'] = 0
        one['to_cause_finder'] = one.get('to_cause_finder', 0) + 1
        if outcome is None or outcome.error:
            why = outcome.error if outcome else 'no time left in the hook'
            context.notes.append(f'the cause finder for {one["id"]} '
                                 f'failed: {why}; the cycle goes on')
            continue
        _record(context, cycle, one['findings'][0], outcome.answer,
                one['id'])


def run(context, cycle, findings):
    """Runs a cause finder for each finding just at repeat_limit."""
    settings = cycle['settings']
    due = [f for f in findings if f['status'] == 'open' and
           f.get('failed_repairs', 0) >= settings['repeat_limit']]
    if not due:
        return
    store = context.store
    assumptions = _assumptions(context, cycle)
    texts, pages = cards.step_prompt('cause_finder')
    jobs = []
    for finding in due:
        folder = run_lib.make_run_folder()
        tries = _tries(store, cycle, finding, folder)
        knowledge = cards.copy_knowledge(folder, pages)
        jobs.append(run_lib.Job(
            step='cause_finder', label=f'cause-{finding["id"]}',
            card=cards.cause_finder(store.target, finding, tries,
                                    assumptions, cycle, settings, knowledge),
            schema=context_lib.schema('cause_finder'),
            prompt_file=cards.write_prompt(folder, texts),
            run_folder=folder))
    outcomes = context_lib.run_jobs(context, jobs, settings)
    for finding, outcome in zip(due, outcomes or [None] * len(due)):
        finding['failed_repairs'] = 0
        if outcome is None or outcome.error:
            why = outcome.error if outcome else 'no time left in the hook'
            context.notes.append(f'the cause finder for {finding["id"]} '
                                 f'failed: {why}; the cycle goes on')
            continue
        _record(context, cycle, finding['id'], outcome.answer)
