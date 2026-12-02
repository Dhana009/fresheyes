"""PreToolUse hook (Bash): remembers when the session's Bash command started.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_bash_start

Kept in the project's .fresheyes/ folder (one of the places fresheyes writes,
spec.md Files; the PostToolUse hook removes it once read), so the PostToolUse
hook can queue the files of a known kind that the command changed (as
truescribe's decision 0016 does).
"""

import hashlib
import os
import sys
import time

from fresheyes import hook_input
from fresheyes import state

_STARTS = 'bash-starts'


def start_file(project_root, session_id):
    """Returns the file that keeps a session's latest Bash start."""
    key = hashlib.sha256(str(session_id).encode()).hexdigest()
    return os.path.join(state.state_root(project_root), _STARTS,
                        key + '.json')


def started_at(project_root, session_id):
    """Returns the latest Bash start (epoch seconds) or None."""
    value = state.read_json(start_file(project_root, session_id), {}).get(
        'started_at')
    return float(value) if isinstance(value, (int, float)) else None


def clear(project_root, session_id):
    """Removes a session's Bash start once the PostToolUse hook read it."""
    try:
        os.remove(start_file(project_root, session_id))
    except OSError:
        pass


def main(raw, environ):
    """Records the start; always exits 0."""
    if hook_input.inner(environ):
        return 0
    data = hook_input.read(raw)
    if data.get('tool_name') != 'Bash' or not data.get('session_id'):
        return 0
    project_root = hook_input.project_root(data, environ)
    try:
        state.ensure_state_root(project_root)
        state.write_json(start_file(project_root, data['session_id']),
                         {'started_at': time.time() - 1})
    except OSError:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.stdin.read(), os.environ))
