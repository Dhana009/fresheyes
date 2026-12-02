"""What every fresheyes hook reads first: its JSON input and the project.

Every hook exits at once inside a process fresheyes started (the inner
variable), as truescribe's hooks do in case safe mode changes, and copies the
hub's values (userconfig.py) so bin/fresheyes run by the session sees them.
"""

import json

from fresheyes import constants
from fresheyes import project
from fresheyes import userconfig


def inner(environ):
    """Returns whether this hook runs inside a fresheyes process."""
    return environ.get(constants.INNER_ENV) == constants.INNER_VALUE


def read(raw):
    """Returns the hook's JSON input as a dict ({} when unreadable)."""
    try:
        data = json.loads(raw or '{}')
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def project_root(data, environ):
    """Returns the project root by the front door's own rule (project.root):
    the git top folder of CLAUDE_PROJECT_DIR, else of the input's cwd."""
    return project.root(environ, data.get('cwd'))


def refresh_hub(environ):
    """Copies the hub's values; never fails the hook."""
    try:
        userconfig.refresh(environ)
    except (OSError, ValueError):
        pass
