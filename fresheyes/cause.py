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

from fresheyes import cards
from fresheyes import context as context_lib
from fresheyes import request as request_lib
from fresheyes import run as run_lib
from fresheyes import state
from fresheyes import store as store_lib


def _tries(store, cycle, finding, folder):
    """Copies each try's copy and its diff into a run folder.

    Returns:
        [{"round", "copy", "diff"}] with run-folder paths.
    """
    tries = []
    for number in finding.get('tried_rounds', []):
        text = store.read_copy(cycle['cycle'], number) or ''
        before = store.read_copy(cycle['cycle'], number - 1) or ''
        copy = f'tries/round-{number}/{store.target}'
        diff = f'tries/round-{number}.diff'
        run_lib.copy_text(folder, copy, text)
        run_lib.copy_text(folder, diff, ''.join(difflib.unified_diff(
            before.splitlines(True), text.splitlines(True),
            f'round-{number - 1}', f'round-{number}')) or '(no change)\n')
        tries.append({'round': number, 'copy': copy, 'diff': diff})
    return tries


def run(context, cycle, findings):
    """Runs a cause finder for each finding just at repeat_limit."""
    settings = cycle['settings']
    due = [f for f in findings if f['status'] == 'open' and
           f.get('failed_repairs', 0) >= settings['repeat_limit']]
    if not due:
        return
    store = context.store
    assumptions = request_lib.section(
        context.work, cycle['kind_def'].get('assumptions_from')) or \
        'none stated'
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
        cycle['proposal_count'] = cycle.get('proposal_count', 0) + 1
        entry = {'finding': finding['id'],
                 'proposal': f'c{cycle["cycle"]}-cause-'
                             f'{cycle["proposal_count"]}',
                 'assumption': outcome.answer['assumption'],
                 'evidence': outcome.answer['evidence'],
                 'round': cycle['round'], 'time': state.now()}
        store.append(cycle['cycle'], store_lib.PROPOSALS, entry)
        context.proposals.append({key: entry[key] for key in
                                  ('finding', 'proposal', 'assumption',
                                   'evidence')})
