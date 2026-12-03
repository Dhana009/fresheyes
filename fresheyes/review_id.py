"""Names a review: its id, and the files of a --work review (spec part 1).

The v0.1 form names one file, and its id is the file's project-relative
path. A --work review's id is its --name ([a-z0-9-]{1,40}), else 'w-' and
the first 8 hex digits of the sha256 of the sorted paths joined by newlines.
"""

import hashlib
import os
import re

from fresheyes import project
from fresheyes import store as store_lib

_NAME = re.compile(r'^[a-z0-9-]{1,40}$')


def for_work(paths, name=None):
    """Returns a --work review's id.

    Raises:
        ValueError: a name outside [a-z0-9-]{1,40}.
    """
    if name is not None:
        if not _NAME.match(name):
            raise ValueError(f'--name {name!r}: use 1 to 40 of a-z, 0-9 '
                             'and -')
        return name
    joined = '\n'.join(sorted(paths))
    return 'w-' + hashlib.sha256(joined.encode('utf-8')).hexdigest()[:8]


def work_paths(project_root, given, cwd=None):
    """Returns the --work files as sorted project-relative paths.

    Raises:
        ValueError: a path outside the project, or not a file.
    """
    found = []
    for name in given:
        relative = project.target(project_root, name, cwd)
        if not os.path.isfile(os.path.join(project_root,
                                           *relative.split('/'))):
            raise ValueError(f'not a file: {name}')
        if relative not in found:
            found.append(relative)
    return sorted(found)


def resolve(project_root, name, cwd=None):
    """Returns the id a command names: a --work review's id as written, else
    a file's project-relative path.

    Raises:
        ValueError: neither, or a file outside the project.
    """
    try:
        if store_lib.Store(project_root, name).is_work_id():
            return name
    except ValueError:
        pass
    return project.target(project_root, name, cwd)
