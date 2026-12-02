"""The fresh fixer and code's write-back (spec.md; design.md step 2).

The fixer is a fresh process that may edit only its copy of the target,
within its size budget (stop.max_lines). After it ends, code checks that no
other file in its run folder changed, that the copy is within max_lines, and
that the target still equals the copy the fixer started from; then code, and
only code, writes the copy back. Otherwise the copy is discarded and the round
is incomplete. The write-back is marked in the cycle first, so a hook killed
half-way leaves the target and the record agreeing (finish_write_back).
"""

import hashlib
import os

from fresheyes import cards
from fresheyes import context as context_lib
from fresheyes import run as run_lib
from fresheyes import state
from fresheyes import states
from fresheyes import store as store_lib


def _snapshot(folder, skip):
    """Returns {relative path: content hash} of a folder's files."""
    found = {}
    for root, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(root, name)
            relative = os.path.relpath(path, folder).replace(os.sep, '/')
            if relative in skip:
                continue
            with open(path, 'rb') as handle:
                found[relative] = hashlib.sha256(handle.read()).hexdigest()
    return found


def proposals_for(store, cycle, ids):
    """Returns {finding id: [cause proposals]} for the given findings."""
    found = {}
    for entry in store.read(cycle['cycle'], store_lib.PROPOSALS):
        if entry.get('finding') in ids:
            found.setdefault(entry['finding'], []).append(
                {key: entry.get(key) for key in
                 ('proposal', 'assumption', 'evidence')})
    return found


def run(context, cycle, findings):
    """Runs the fixer on the findings marked fix and writes its copy back.

    Returns:
        True when the copy was written back; False when the round is
        incomplete (already recorded).
    """
    store = context.store
    settings = cycle['settings']
    marked = [f for f in findings if f['status'] == 'marked_fix']
    started_from = context.work
    max_lines = cards.fixer_budget(len(started_from.splitlines()), settings,
                                   cycle.get('more_room', 0))
    texts, pages = cards.step_prompt('fixer')
    folder = run_lib.make_run_folder()
    run_lib.copy_text(folder, store.target, started_from)
    knowledge = cards.copy_knowledge(folder, pages)
    before = _snapshot(folder, {store.target, 'scope.json'})
    job = run_lib.Job(
        step='fixer', edit_path=store.target, label='fixer',
        edit_text=started_from,
        card=cards.fixer(store.target, marked, cycle, settings, knowledge,
                         max_lines, proposals_for(store, cycle,
                                                  {f['id'] for f in marked})),
        schema=context_lib.schema('fixer'),
        prompt_file=cards.write_prompt(folder, texts), run_folder=folder)
    kept = {}

    def keep(outcomes):
        kept['copy'] = state.read_text(os.path.join(
            folder, *store.target.split('/')))
        kept['others'] = _snapshot(folder, {store.target, 'scope.json'})
        del outcomes  # read from the folder only

    outcomes = context_lib.run_jobs(context, [job], settings, keep, cycle,
                                    states.FIXING)
    if outcomes is None:
        context_lib.incomplete(context, cycle, states.FIXING,
                               ['no time left for the fixer'])
        return False
    outcome = outcomes[0]
    if outcome.error:
        context_lib.incomplete(context, cycle, states.FIXING,
                               [f'fixer: {outcome.error}'], outcome.tokens)
        return False
    copy = kept.get('copy')
    if kept.get('others') != before:
        changed = sorted(set(kept.get('others', {})) ^ set(before) |
                         {name for name in before
                          if kept.get('others', {}).get(name) !=
                          before[name]})
        context_lib.incomplete(
            context, cycle, states.FIXING,
            ['the fixer changed files other than its copy '
             f'({", ".join(changed)}); its copy is discarded'],
            outcome.tokens)
        return False
    if copy is None:
        context_lib.incomplete(context, cycle, states.FIXING,
                               ['the fixer left no copy'], outcome.tokens)
        return False
    lines = len(copy.splitlines())
    if lines > max_lines:
        context_lib.incomplete(
            context, cycle, states.FIXING,
            [f'the fixer\'s copy has {lines} lines, over its budget of '
             f'{max_lines}; its copy is discarded'], outcome.tokens,
            fixer_budget=True)
        return False
    if (store.read_work() or '') != started_from:
        context_lib.incomplete(
            context, cycle, states.FIXING,
            ['the target changed while the fixer ran; the fixer\'s copy is '
             'discarded and the target kept'], outcome.tokens)
        return False
    for result in outcome.answer['results']:
        context.changes.append(f'{result["finding"]}: {result["done"]}: '
                               f'{result["what"]}')
    cycle['fixer_tokens'] = outcome.tokens
    write_back(context, cycle, started_from, copy)
    return True


def write_back(context, cycle, started_from, copy):
    """Writes the fixer's copy to the target, marked first in the cycle."""
    store = context.store
    store.write_file(cycle['cycle'], 'fixer-copy.md', copy)
    cycle['write_back'] = {'from': context_lib.text_hash(started_from),
                           'to': context_lib.text_hash(copy)}
    store.write_cycle(cycle)
    state.write_text(store.work_path(), copy)
    finish_write_back(context, cycle)


def finish_write_back(context, cycle):
    """Completes a marked write-back: the target is the fixer's copy, the
    cycle has left it there, and the checks come next.

    A write-back marked but not done (the hook was killed before it wrote)
    is done now; one the author has since changed is left to the rewrite
    check.

    Returns:
        Whether a write-back was completed.
    """
    mark = cycle.get('write_back')
    if not mark:
        return False
    store = context.store
    now = context_lib.text_hash(store.read_work() or '')
    if now == mark['from']:
        copy = store.read_file(cycle['cycle'], 'fixer-copy.md')
        if copy is not None:
            state.write_text(store.work_path(), copy)
            now = context_lib.text_hash(copy)
    if now == mark['to']:
        cycle['left_hash'] = mark['to']
        cycle['resume'] = states.CHECKING
    cycle['write_back'] = None
    store.write_cycle(cycle)
    context.reread()
    return now == mark['to']
