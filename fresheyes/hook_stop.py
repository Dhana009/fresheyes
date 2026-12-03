"""Stop hook (quick): the learn reminder, then the background review's line.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_stop

Calls no model. With learn_step "ask", a review of this session that ended
with fixes and has no learned answer stops the turn once, so the agent
answers (v0.3 spec part 5); "note" tells the person in one line instead;
each review is reminded once only. With auto_review on and a target queued,
it tells the person in one line that a review runs in the background.
Always exits 0.
"""

import json
import os
import sys

from fresheyes import hook_input
from fresheyes import learn
from fresheyes import log
from fresheyes import queue
from fresheyes import settings as settings_lib


def _reminder(project_root, session, settings):
    """Returns the learn reminder's hook output, or None."""
    step = settings.get('learn_step', 'ask')
    if step == 'off':
        return None
    due = learn.due(project_root, session)
    if not due:
        return None
    text = ' '.join(f'fresheyes: {ident} ended with fixes. {line}'
                    for ident, line in due)
    if step == 'ask':
        return {'decision': 'block', 'reason': text}
    return {'systemMessage': text}


def main(raw, environ):
    """Runs the hook; returns (stdout text, exit code)."""
    if hook_input.inner(environ):
        return '', 0
    data = hook_input.read(raw)
    project_root = hook_input.project_root(data, environ)
    try:
        settings = settings_lib.load(project_root)
    except (OSError, ValueError):
        return '', 0
    try:
        reminder = _reminder(project_root, data.get('session_id'), settings)
    except (OSError, ValueError) as error:
        log.error('hook_stop: learn reminder', str(error))
        reminder = None
    if reminder:
        return json.dumps(reminder), 0
    if not settings.get('auto_review'):
        return '', 0
    try:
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
