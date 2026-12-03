"""The fresh fixer and code's write-back (spec.md; design.md step 2).

The fixer is a fresh process that may edit only its copies of the work's text
files, each within its size budget (stop.max_lines, a map). After it ends,
code checks that no other file in its run folder changed, that each copy is
within its budget, and that each work file still equals the copy the fixer
started from; then code, and only code, writes the copies back. Otherwise the
copies are discarded and the round is incomplete. The write-back is marked in
the cycle first, file by file, so a hook killed half-way leaves the work and
the record agreeing (finish_write_back).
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
    """Runs the fixer on the findings marked fix and writes its copies back.

    Returns:
        True when the copies were written back; False when the round is
        incomplete (already recorded).
    """
    store = context.store
    settings = cycle['settings']
    marked = [f for f in findings if f['status'] == 'marked_fix']
    started_from = context.work
    paths = started_from.text_paths()
    max_lines = cards.fixer_budgets(started_from, settings,
                                    cycle.get('more_room', 0))
    texts, pages = cards.step_prompt('fixer')
    folder = run_lib.make_run_folder()
    for path in paths:
        run_lib.copy_text(folder, path, started_from.texts[path])
    knowledge = cards.copy_knowledge(folder, pages)
    skip = set(paths) | {'scope.json'}
    before = _snapshot(folder, skip)
    job = run_lib.Job(
        step='fixer', edit_paths=tuple(paths), label='fixer',
        edit_texts={path: started_from.texts[path] for path in paths},
        card=cards.fixer(paths, marked, cycle, settings, knowledge,
                         max_lines, proposals_for(store, cycle,
                                                  {f['id'] for f in marked})),
        schema=context_lib.schema('fixer'),
        prompt_file=cards.write_prompt(folder, texts), run_folder=folder)
    kept = {}

    def keep(outcomes):
        kept['copies'] = {path: state.read_text(os.path.join(
            folder, *path.split('/'))) for path in paths}
        kept['others'] = _snapshot(folder, skip)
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
    problem, budget = _check_copies(kept, before, max_lines)
    now = store.read_work()
    if problem is None and (now is None or now.hash() != started_from.hash()):
        # A work file changed, or can no longer be read (deleted, say):
        # either way the author's work wins and nothing is written.
        problem = ('the target changed while the fixer ran; the fixer\'s '
                   'copy is discarded and the target kept')
    if problem is not None:
        context_lib.incomplete(context, cycle, states.FIXING, [problem],
                               outcome.tokens, fixer_budget=budget)
        return False
    for result in outcome.answer['results']:
        context.changes.append(f'{result["finding"]}: {result["done"]}: '
                               f'{result["what"]}')
    cycle['fixer_tokens'] = outcome.tokens
    write_back(context, cycle, started_from,
               started_from.with_texts(kept['copies']))
    return True


def _check_copies(kept, before, max_lines):
    """Returns (why the fixer's copies are discarded or None, whether that is
    its size budget)."""
    others = kept.get('others', {})
    if others != before:
        changed = sorted(set(others) ^ set(before) |
                         {name for name in before
                          if others.get(name) != before[name]})
        return ('the fixer changed files other than its copy '
                f'({", ".join(changed)}); its copy is discarded'), False
    missing = [path for path, text in kept['copies'].items() if text is None]
    if missing:
        return f'the fixer left no copy of {", ".join(missing)}', False
    for path, text in kept['copies'].items():
        lines = len(text.splitlines())
        if lines > max_lines[path]:
            return (f'the fixer\'s copy of {path} has {lines} lines, over its '
                    f'budget of {max_lines[path]}; its copies are '
                    'discarded'), True
    return None, False


def write_back(context, cycle, started_from, copy):
    """Writes the fixer's copies to the work, marked first in the cycle."""
    store = context.store
    store.save_fixer_copy(cycle['cycle'], copy)
    cycle['write_back'] = {'from': started_from.hashes(),
                           'to': copy.hashes()}
    store.write_cycle(cycle)
    store.write_work(copy)
    finish_write_back(context, cycle)


def finish_write_back(context, cycle):
    """Completes a marked write-back: each work file is the fixer's copy,
    the cycle has left it there, and the checks come next.

    A file marked but not written (the hook was killed before it wrote) is
    written now; one the author has since changed is left to the rewrite
    check.

    Returns:
        Whether a write-back was completed.
    """
    mark = cycle.get('write_back')
    if not mark:
        return False
    store = context.store
    now = store.read_work()
    copy = store.read_fixer_copy(cycle['cycle'])
    if now is not None and copy is not None:
        due = [path for path in now.paths
               if now.file_hash(path) == mark['from'].get(path) and
               mark['from'].get(path) != mark['to'].get(path)]
        if due:
            store.write_work(copy, only=due)
            now = store.read_work()
    done = now is not None and now.hashes() == mark['to']
    if done:
        cycle['left_hash'] = now.hash()
        cycle['resume'] = states.CHECKING
    cycle['write_back'] = None
    store.write_cycle(cycle)
    context.reread()
    return done
