"""The learn step (v0.3 spec parts 3 to 5): a review that fixed something asks
which skill, plugin, character or rule file made the work, so the fix
reaches that file and does not come back.

Code keeps the state: cycle.json "learn" (waiting, source, none or null) and
.fresheyes/learn-waiting.json, a short list of {"id", "cycle", "session",
"reminded"} that the Stop hook reads instead of every target. The agent
answers with fresheyes learned; nothing here calls a model.
"""

import os

from fresheyes import log
from fresheyes import report
from fresheyes import state
from fresheyes import states
from fresheyes import store as store_lib
from fresheyes import userconfig

WAITING_NAME = 'learn-waiting.json'
WAITING_LOCK = 'learn-waiting.lock'
_ENDS = (states.PASSED, states.CLOSED)
_WHY_CHARS = 300


def waiting_path(project_root):
    """Returns .fresheyes/learn-waiting.json."""
    return os.path.join(state.state_root(project_root), WAITING_NAME)


def _change(project_root, change):
    """Reads, changes and writes the waiting list under its lock; returns
    the new list. change(items) returns the new list."""
    with state.held(os.path.join(state.state_root(project_root),
                                 WAITING_LOCK)):
        items = state.read_json(waiting_path(project_root), [])
        new = change(list(items))
        if new != items:
            state.write_json(waiting_path(project_root), new)
        return new


def fixed_ids(store, cycle):
    """Returns the ids of a cycle's findings that were fixed."""
    return [one['id'] for one in store.read_list(cycle['cycle'])
            if one['status'] == 'fixed']


def text(target, count, project_root):
    """Returns the step's text for one review."""
    command = userconfig.bin_command()
    return (f'Learn from it: {count} finding(s) were fixed in the work. If a '
            'skill, plugin, character or rule file made this work, it is '
            'missing whatever every future piece of work of this kind should '
            'get right; treat a check the person gave as such a rule unless '
            'they said it was a one-off. Ask the person first; only after '
            'their yes, fix that file and add the case to its evals/, then: '
            f'{command} learned {target} --source <file> --test '
            f'<case folder>. Otherwise: {command} learned {target} --none '
            f'--why "...". Run fresheyes learned from {project_root}.')


def start(store, cycle):
    """Sets a cycle's "learn" once, when it ends; returns whether it waits
    for an answer (passed or closed with a fixed finding, step not off)."""
    if 'learn' in cycle:
        return cycle['learn'] == 'waiting'
    step = cycle['settings'].get('learn_step', 'ask')
    waits = (cycle['state'] in _ENDS and step != 'off' and
             bool(fixed_ids(store, cycle)))
    cycle['learn'] = 'waiting' if waits else None
    store.write_cycle(cycle)
    if waits:
        entry = {'id': store.target, 'cycle': cycle['cycle'],
                 'session': cycle.get('session'), 'reminded': False}
        _change(store.project_root, lambda items: items + [entry])
    return waits


def output(store, cycle):
    """Returns the command output's "learn" value, or None."""
    if cycle.get('learn') != 'waiting':
        return None
    fixed = fixed_ids(store, cycle)
    return {'fixed': fixed, 'next': text(store.target, len(fixed),
                                         store.project_root)}


def _path(value, cwd):
    """Returns an existing path made absolute; raises ValueError."""
    full = os.path.realpath(os.path.join(cwd or os.getcwd(),
                                         os.path.expanduser(value)))
    if not os.path.exists(full):
        raise ValueError(f'not found: {value}')
    return full


def answer(project_root, target, options, cwd=None, patterns=None):
    """Records the agent's answer: fresheyes learned.

    Args:
        project_root: The project root.
        target: The review's id.
        options: {"source", "test", "none", "why"} as given.
        cwd: The caller's working folder, for relative paths.
        patterns: secret_patterns, to mask --why.

    Returns:
        {"target", "cycle", "learn", "source", "test"}.

    Raises:
        ValueError: a bad form, a missing path, or no cycle waiting.
    """
    source, test = options.get('source'), options.get('test')
    none, why = options.get('none'), options.get('why')
    if bool(source) == bool(none):
        raise ValueError('give --source PATH or --none --why TEXT')
    if none and not why:
        raise ValueError('--none needs --why')
    if none and test:
        raise ValueError('--test goes with --source')
    store = store_lib.Store(project_root, target)
    cycle = store.latest()
    if cycle is None or cycle.get('learn') != 'waiting':
        done = cycle is not None and cycle.get('learn') in ('source', 'none')
        raise ValueError(f'{target}: no ended review waits for this answer '
                         f'in {project_root}'
                         + (' (already answered)' if done else '')
                         + ('' if cycle else '; run it from the project '
                            'the review is in'))
    paths = {'source': _path(source, cwd) if source else None,
             'test': _path(test, cwd) if test else None}
    cycle['learn'] = 'none' if none else 'source'
    cycle['learn_source'], cycle['learn_test'] = paths['source'], paths['test']
    cycle['learn_why'] = (report.mask(why, patterns)[:_WHY_CHARS] if why
                          else None)
    store.write_cycle(cycle)
    _change(project_root, lambda items: [
        one for one in items
        if not (one['id'] == target and one['cycle'] == cycle['cycle'])])
    log.append('learned', project=project_root, id=target,
               cycle=cycle['cycle'], answer=cycle['learn'],
               source=paths['source'], test=paths['test'],
               fixed=len(fixed_ids(store, cycle)))
    return {'target': target, 'cycle': cycle['cycle'],
            'learn': cycle['learn'], **paths}


def due(project_root, session):
    """Marks this session's waiting entries reminded; returns them as
    [(id, text)]. Reads only learn-waiting.json."""
    if not session or not os.path.exists(waiting_path(project_root)):
        return []
    found = []

    def change(items):
        new = []
        for one in items:
            if one.get('session') == session and not one.get('reminded'):
                one = dict(one, reminded=True)
                found.append(one)
            new.append(one)
        return new

    _change(project_root, change)
    out = []
    for one in found:
        store = store_lib.Store(project_root, one['id'])
        cycle = store.latest()
        count = len(fixed_ids(store, cycle)) if cycle else 0
        out.append((one['id'], text(one['id'], count, project_root)))
    return out
