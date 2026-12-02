"""SessionStart hook: the front door's path and the hub's values.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_session_start

Writes ~/.claude/fresheyes/front-door.json ({"bin", "version"}) so other
plugins find fresheyes, and copies the userConfig values Claude Code gives
this hook into userconfig.json (userconfig.py). Exits at once inside a
process fresheyes started. Never blocks the session: always exits 0.
"""

import json
import os
import sys

from fresheyes import constants
from fresheyes import state
from fresheyes import userconfig


def front_door():
    """Returns front-door.json's contents."""
    root = userconfig.plugin_root()
    with open(os.path.join(root, '.claude-plugin', 'plugin.json'),
              encoding='utf-8') as handle:
        version = json.load(handle).get('version', 'unknown')
    return {'bin': os.path.join(root, 'bin', 'fresheyes'), 'version': version}


def main(environ):
    """Runs the hook; returns its exit code (always 0)."""
    if environ.get(constants.INNER_ENV) == constants.INNER_VALUE:
        return 0
    try:
        state.write_json(state.user_file(constants.FRONT_DOOR_NAME),
                         front_door())
        userconfig.refresh(environ)
    except (OSError, ValueError) as error:
        sys.stderr.write(f'fresheyes: session start: {error}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(os.environ))
