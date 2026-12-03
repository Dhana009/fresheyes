"""PostToolUse hook: queues a written file of a known kind for review.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_queue

Unless auto_review is 'off', a file the session wrote (Write, Edit, MultiEdit,
NotebookEdit, or a Bash command that changed it since it started) whose kind
has gate on_request is queued, and so is every open review whose work holds
it (index.json; v0.2 spec part 1); when the turn ends the background Stop
hook reviews it, or with 'ask' the quick one has the agent ask first.
Never blocks: always exits 0.
"""

import os
import sys

from fresheyes import hook_bash_start
from fresheyes import hook_input
from fresheyes import kinds
from fresheyes import queue
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import store as store_lib

_FILE_TOOLS = ('Write', 'Edit', 'MultiEdit', 'NotebookEdit')
_SKIP = ('.git', '.fresheyes', 'node_modules', '__pycache__', '.venv')


def reviewable(target, settings):
    """Returns whether a target is of a known kind with gate on_request."""
    try:
        _, kind = kinds.kind_for(target, settings)
    except ValueError:
        return False
    return kind.get('gate', 'on_request') == 'on_request'


def _relative(project_root, path, cwd):
    """Returns a file's project-relative path, or None outside the project."""
    full = os.path.realpath(os.path.join(cwd or project_root, path))
    relative = os.path.relpath(full, project_root)
    try:
        return state.target_path(relative.replace(os.sep, '/'))
    except ValueError:
        return None


def changed_since(project_root, since):
    """Returns the project's files changed since a time (epoch seconds)."""
    found = []
    for root, folders, names in os.walk(project_root):
        folders[:] = [name for name in folders if name not in _SKIP]
        for name in names:
            path = os.path.join(root, name)
            try:
                if os.path.getmtime(path) >= since:
                    found.append(os.path.relpath(path, project_root).replace(
                        os.sep, '/'))
            except OSError:
                continue
    return found


def main(raw, environ):
    """Queues what the tool call wrote; always exits 0."""
    if hook_input.inner(environ):
        return 0
    data = hook_input.read(raw)
    project_root = hook_input.project_root(data, environ)
    tool = data.get('tool_name')
    since = None
    if tool == 'Bash':
        since = hook_bash_start.started_at(project_root,
                                           data.get('session_id', ''))
        hook_bash_start.clear(project_root, data.get('session_id', ''))
    try:
        settings = settings_lib.load(project_root)
        if settings_lib.auto_review(settings) == 'off':
            return 0
        given = data.get('tool_input') or {}
        if tool in _FILE_TOOLS:
            path = given.get('file_path') or given.get('notebook_path')
            names = [_relative(project_root, path, data.get('cwd'))] \
                if path else []
        elif tool == 'Bash':
            names = changed_since(project_root, since) if since else []
        else:
            names = []
        for name in names:
            if name and reviewable(name, settings):
                queue.add(project_root, name, 'write')
            for ident in store_lib.open_ids(project_root, name) if name \
                    else []:
                if ident != name:
                    queue.add(project_root, ident, 'write')
    except (OSError, ValueError) as error:
        sys.stderr.write(f'fresheyes: queue: {error}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.stdin.read(), os.environ))
