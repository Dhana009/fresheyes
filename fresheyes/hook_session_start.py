"""SessionStart hook: the guide, the front door's path and the hub's values.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_session_start

Writes ~/.claude/fresheyes/front-door.json ({"bin", "version"}) so other
plugins find fresheyes, copies the userConfig values Claude Code gives this
hook into userconfig.json (userconfig.py), and checks every target's timeout
(person_timeout_days). It writes the weekly report when one is due
(weekly.py). With the setting guide on, it adds defaults/guide.md
to the session's context on every source (startup, resume, clear, compact;
v0.2 spec part 4). Exits at once inside a process fresheyes started. Never
blocks the session: always exits 0.
"""

import json
import os
import sys

from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_input
from fresheyes import kinds
from fresheyes import log
from fresheyes import queue
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import store as store_lib
from fresheyes import userconfig
from fresheyes import weekly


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


def guide_text():
    """Returns defaults/guide.md with bin/fresheyes's full path."""
    text = state.read_text(os.path.join(kinds.defaults_dir(), 'guide.md'))
    if text is None:
        raise ValueError('defaults/guide.md is missing')
    return text.replace('{bin}', userconfig.bin_command())


def main(environ, raw='{}'):
    """Runs the hook; returns (stdout text, exit code), always exit 0."""
    if hook_input.inner(environ):
        return '', 0
    data = hook_input.read(raw)
    project_root = hook_input.project_root(data, environ)
    try:
        state.write_json(state.user_file(constants.FRONT_DOOR_NAME),
                         front_door())
        userconfig.refresh(environ)
        check_timeouts(project_root)
    except (OSError, ValueError) as error:
        sys.stderr.write(f'fresheyes: session start: {error}\n')
    try:
        settings = settings_lib.load(project_root)
        weekly.run_if_due(settings)
    except (OSError, ValueError, KeyError) as error:
        log.error('hook_session_start: weekly report', str(error))
        settings = None
    try:
        settings = settings or settings_lib.load(project_root)
        if not settings.get('guide', True):
            return '', 0
        return json.dumps({'hookSpecificOutput': {
            'hookEventName': 'SessionStart',
            'additionalContext': guide_text()}}), 0
    except (OSError, ValueError) as error:
        log.error('hook_session_start', str(error))
        return '', 0


if __name__ == '__main__':
    TEXT, CODE = main(os.environ, sys.stdin.read())
    sys.stdout.write(TEXT)
    sys.exit(CODE)
