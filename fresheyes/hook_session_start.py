"""SessionStart hook: the front door's path and the hub's values.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_session_start

Writes ~/.claude/fresheyes/front-door.json ({"bin", "version"}) so other
plugins find fresheyes, copies the userConfig values Claude Code gives this
hook into userconfig.json (userconfig.py), and checks every target's timeout
(person_timeout_days). Exits at once inside a process fresheyes started.
Never blocks the session: always exits 0.
"""

import json
import os
import sys

from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_input
from fresheyes import queue
from fresheyes import state
from fresheyes import store as store_lib
from fresheyes import userconfig


def front_door():
    """Returns front-door.json's contents."""
    root = userconfig.plugin_root()
    with open(os.path.join(root, '.claude-plugin', 'plugin.json'),
              encoding='utf-8') as handle:
        version = json.load(handle).get('version', 'unknown')
    return {'bin': os.path.join(root, 'bin', 'fresheyes'), 'version': version}


def check_timeouts(project_root):
    """Closes every cycle that waited past person_timeout_days."""
    for target in queue.all_targets(project_root):
        store = store_lib.Store(project_root, target)
        controller.check_timeout(store, store.latest())


def main(environ, raw='{}'):
    """Runs the hook; returns its exit code (always 0)."""
    if hook_input.inner(environ):
        return 0
    try:
        state.write_json(state.user_file(constants.FRONT_DOOR_NAME),
                         front_door())
        userconfig.refresh(environ)
        check_timeouts(hook_input.project_root(hook_input.read(raw),
                                               environ))
    except (OSError, ValueError) as error:
        sys.stderr.write(f'fresheyes: session start: {error}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(os.environ, sys.stdin.read()))
