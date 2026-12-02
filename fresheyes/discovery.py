"""Round 1: find once, widely (spec.md, Merge; design.md step 1).

Each perspective of the cycle's size row runs in its own fresh processes over
the whole work; code checks and merges their answers into one frozen list.
"""

from fresheyes import cards
from fresheyes import context as context_lib
from fresheyes import kinds
from fresheyes import merge
from fresheyes import run as run_lib
from fresheyes import states


def _prepare(job_folder, target, text, pages):
    """Copies the work and the knowledge pages into a run folder."""
    run_lib.copy_text(job_folder, target, text)
    return cards.copy_knowledge(job_folder, pages)


def run(context, cycle):
    """Round 1: discovery runs per perspective, merged by code."""
    store = context.store
    settings = cycle['settings']
    store.save_copy(cycle['cycle'], 1, context.work)
    cycle['left_hash'] = context_lib.text_hash(context.work)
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
                schema=context_lib.schema('discovery'),
                prompt_file=cards.write_prompt(folder, texts),
                run_folder=folder, label=f'{name}-{number}'))
    outcomes = context_lib.run_jobs(context, jobs, settings, cycle=cycle,
                                    phase=states.FINDING)
    if outcomes is None:
        context_lib.incomplete(context, cycle, states.FINDING,
                               ['no time left for round 1'])
        return
    failed = [f'{job.label}: {out.error}' for job, out in
              zip(jobs, outcomes) if out.error]
    tokens = sum(out.tokens for out in outcomes)
    if failed:
        context_lib.incomplete(context, cycle, states.FINDING, failed,
                               tokens)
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
        cycle['state'] = states.FIXING
    else:
        cycle['state'] = states.PASSED
        cycle['ended_by'] = 'round_1'
    cycle['resume'] = None
    store.write_cycle(cycle)
    late_ids = [late['id'] for late in cycle['late'] if late['round'] == 1]
    context_lib.record(store, cycle, {'late_finds': late_ids,
                                      'tokens': tokens},
                       ended_by=cycle['ended_by'])
