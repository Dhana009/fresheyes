"""Stop hook (quick): announces the targets the background review takes.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_stop

Calls no model; with auto_review on and a target queued, it tells the person
in one line that a review runs in the background. Always exits 0.
"""

import json
import os
import sys

from fresheyes import hook_input
from fresheyes import queue
from fresheyes import settings as settings_lib


def main(raw, environ):
    """Runs the hook; returns (stdout text, exit code)."""
    if hook_input.inner(environ):
        return '', 0
    data = hook_input.read(raw)
    project_root = hook_input.project_root(data, environ)
    try:
        if not settings_lib.load(project_root).get('auto_review'):
            return '', 0
        waiting = queue.targets(project_root)
    except (OSError, ValueError):
        return '', 0
    if not waiting:
        return '', 0
    return json.dumps({'systemMessage': f'fresheyes: reviewing {waiting[0]} '
                                        'in the background.'}), 0


if __name__ == '__main__':
    TEXT, CODE = main(sys.stdin.read(), os.environ)
    sys.stdout.write(TEXT)
    sys.exit(CODE)
