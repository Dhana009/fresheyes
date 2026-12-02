"""Targets waiting for the automatic review (spec.md, Automatic review).

A target is queued (<target folder>/queued) when the session writes it, when
decide marks a finding on it, and when a ruling on it is recorded; the
background Stop hook takes one queued target per stop and unqueues it.
"""

import os

from fresheyes import state
from fresheyes import store as store_lib


def add(project_root, target, why):
    """Queues a target, keeping the first time it was queued."""
    store = store_lib.Store(project_root, target)
    path = os.path.join(store.dir, store_lib.QUEUED)
    old = state.read_json(path, {})
    state.ensure_state_root(project_root)
    state.write_json(path, {'target': store.target,
                            'queued_at': old.get('queued_at') or state.now(),
                            'why': why})


def remove(project_root, target):
    """Unqueues a target."""
    store = store_lib.Store(project_root, target)
    try:
        os.remove(os.path.join(store.dir, store_lib.QUEUED))
    except OSError:
        pass


def targets(project_root):
    """Returns the queued targets, the longest queued first."""
    root = os.path.join(state.state_root(project_root), 'targets')
    if not os.path.isdir(root):
        return []
    found = []
    for folder in os.listdir(root):
        entry = state.read_json(os.path.join(root, folder, store_lib.QUEUED),
                                {})
        if entry.get('target'):
            found.append((entry.get('queued_at', ''), entry['target']))
    return [target for _, target in sorted(found)]


def all_targets(project_root):
    """Returns every target fresheyes has a folder for."""
    root = os.path.join(state.state_root(project_root), 'targets')
    if not os.path.isdir(root):
        return []
    found = []
    for folder in sorted(os.listdir(root)):
        store_dir = os.path.join(root, folder)
        numbers = [name for name in os.listdir(store_dir)
                   if name.startswith('cycle-')]
        for name in numbers[:1]:
            cycle = state.read_json(os.path.join(store_dir, name,
                                                 'cycle.json'), {})
            if cycle.get('target'):
                found.append(cycle['target'])
    return found
