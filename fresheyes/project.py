"""Finds the project root and names a target inside it (spec.md, Files)."""

import os
import subprocess

from fresheyes import constants
from fresheyes import state


def root(environ=None, cwd=None):
    """Returns the project root, as a real path.

    One rule for the hooks and the front door, so a session started in a
    subfolder keeps one state folder: start at CLAUDE_PROJECT_DIR (set for
    hooks), else the working folder; the root is that folder's git top
    folder, else the folder itself.
    """
    environ = os.environ if environ is None else environ
    start = environ.get(constants.PROJECT_DIR_ENV) or cwd or os.getcwd()
    try:
        done = subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                              cwd=start, capture_output=True, text=True,
                              timeout=10, check=False)
        if done.returncode == 0 and done.stdout.strip():
            return os.path.realpath(done.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return os.path.realpath(start)


def target(project_root, name, cwd=None):
    """Returns a file's project-relative path, '/' separated.

    Args:
        project_root: The project root.
        name: The file as the caller wrote it: relative to the working
            folder, or absolute.
        cwd: The working folder; os.getcwd() when None.

    Raises:
        ValueError: the file is outside the project.
    """
    cwd = cwd or os.getcwd()
    full = os.path.realpath(os.path.join(cwd, name))
    relative = os.path.relpath(full, project_root)
    return state.target_path(relative.replace(os.sep, '/'))
