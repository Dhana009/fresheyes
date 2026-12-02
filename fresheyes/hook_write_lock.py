"""PreToolUse hook: the write lock, a guard against accidents (spec.md, Files).

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_write_lock

Denies Write, Edit, MultiEdit and NotebookEdit of a file in
<project>/.fresheyes/ or ~/.claude/fresheyes/, and a Bash command whose text
names the .fresheyes folder or ~/.claude/fresheyes, but not the project's
.claude/fresheyes/ settings layer. A command that changes the folders indirectly is not caught
(design.md, "Not locked").
"""

import json
import os
import re
import sys

from fresheyes import constants
from fresheyes import hook_input
from fresheyes import state

_FILE_TOOLS = ('Write', 'Edit', 'MultiEdit', 'NotebookEdit')
_REASON = ('fresheyes: its state and settings folders are written only by '
           'fresheyes itself (verdicts, rulings, copies). Use the fresheyes '
           'commands instead; the person rules by typing "fresheyes rule ...".')


def _inside(path, folder):
    """Returns whether path is the folder or inside it."""
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)


def file_denied(path, project_root, cwd):
    """Returns whether a tool may not write this file."""
    if not path:
        return False
    full = os.path.join(cwd or project_root, os.path.expanduser(path))
    return (_inside(full, state.state_root(project_root)) or
            _inside(full, state.user_dir()))


def command_denied(command):
    """Returns whether a Bash command's text names a fresheyes folder."""
    if constants.STATE_DIR in command:
        return True
    home = re.escape(os.path.expanduser('~'))
    pattern = (r'(~|\$HOME|\$\{HOME\}|' + home +
               r')/\.claude/fresheyes(?![\w.-])')
    return re.search(pattern, command) is not None


def decide(data, environ):
    """Returns the hook's answer: a deny, or None to allow."""
    tool = data.get('tool_name')
    given = data.get('tool_input') or {}
    project_root = hook_input.project_root(data, environ)
    if tool in _FILE_TOOLS:
        path = given.get('file_path') or given.get('notebook_path')
        denied = file_denied(path, project_root, data.get('cwd'))
    elif tool == 'Bash':
        denied = command_denied(given.get('command') or '')
    else:
        denied = False
    if not denied:
        return None
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                                   'permissionDecision': 'deny',
                                   'permissionDecisionReason': _REASON}}


def main(raw, environ):
    """Runs the hook; returns (stdout text, exit code)."""
    if hook_input.inner(environ):
        return '', 0
    answer = decide(hook_input.read(raw), environ)
    return (json.dumps(answer) if answer else ''), 0


if __name__ == '__main__':
    TEXT, CODE = main(sys.stdin.read(), os.environ)
    sys.stdout.write(TEXT)
    sys.exit(CODE)
