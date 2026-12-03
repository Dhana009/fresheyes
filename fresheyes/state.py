"""Reads and writes fresheyes' files, and nowhere else (spec.md, Files).

Ported from truescribe's state.py (MIT, same owner): its whole-file writes
through a temporary file, its append-only JSON lines and its lock that a dead
process cannot hold. Three places only:

* <project>/.fresheyes/ (a .gitignore of '*'): per target,
  targets/<target with '/' written as '__'>/;
* ~/.claude/fresheyes/: front-door.json, plugins.json, isolation.json,
  notices.jsonl, userconfig.json;
* <tmp>/fresheyes-runs/: run folders (run.py).
"""

import contextlib
import datetime
import fcntl
import json
import os
import posixpath
import tempfile

from fresheyes import constants

_GITIGNORE = '*\n'
_LOCK_NAME = 'lock'
# Lock files this process holds: {path: open descriptor with its flock}.
_HELD = {}


def now():
    """Returns the current time as an ISO 8601 string in UTC."""
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def state_root(project_root):
    """Returns <project>/.fresheyes."""
    return os.path.join(project_root, constants.STATE_DIR)


def user_dir():
    """Returns ~/.claude/fresheyes (HOME read at each call, for tests)."""
    return os.path.join(os.path.expanduser('~'), *constants.USER_DIR)


def user_file(name):
    """Returns the path of one file in ~/.claude/fresheyes."""
    return os.path.join(user_dir(), name)


def runs_root():
    """Returns <tmp>/fresheyes-runs, <tmp> being /tmp where it exists.

    Not the per-user temporary folder: a process's deny list names every
    entry beside its run folder's path (run.beside_paths), and that folder
    can hold hundreds of thousands of entries, while /tmp holds a few dozen.
    """
    base = constants.SYSTEM_TMP
    if not os.path.isdir(base):
        base = tempfile.gettempdir()
    return os.path.join(os.path.realpath(base), constants.RUNS_DIR)


def target_path(target):
    """Returns a target's project-relative path, normalised with '/'.

    Raises:
        ValueError: the path is absolute, empty or climbs out of the project.
    """
    normal = posixpath.normpath(str(target).replace(os.sep, '/'))
    if (not target or posixpath.isabs(normal) or normal in ('.', '..') or
            normal.startswith('../')):
        raise ValueError(f'not a file inside the project: {target!r}')
    return normal


def target_dir(project_root, target):
    """Returns a target's folder: .fresheyes/targets/<path, '/' as '__'>."""
    name = target_path(target).replace('/', '__')
    return os.path.join(state_root(project_root), 'targets', name)


def ensure_state_root(project_root):
    """Makes .fresheyes/ with its .gitignore of '*', once."""
    root = state_root(project_root)
    os.makedirs(root, exist_ok=True)
    path = os.path.join(root, '.gitignore')
    if not os.path.exists(path):
        write_text(path, _GITIGNORE)
    return root


def read_json(path, default):
    """Returns the JSON in a file, or default when missing, broken or of
    another type than default."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return default
    return data if isinstance(data, type(default)) else default


def write_text(path, text):
    """Writes a whole file through a temporary file, so readers never see half
    of it; makes the folder when missing."""
    folder = os.path.dirname(path) or '.'
    os.makedirs(folder, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, suffix='.tmp')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as out:
            out.write(text)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.remove(temporary)
        raise


def write_bytes(path, data):
    """Writes a whole binary file through a temporary file."""
    folder = os.path.dirname(path) or '.'
    os.makedirs(folder, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, suffix='.tmp')
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(data)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.remove(temporary)
        raise


def write_json(path, data):
    """Writes JSON to a file whole (write_text)."""
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + '\n')


def read_text(path):
    """Returns a file's text, or None when it cannot be read."""
    try:
        with open(path, encoding='utf-8', errors='replace') as handle:
            return handle.read()
    except OSError:
        return None


def append_jsonl(path, entry):
    """Appends one JSON line to a file; makes the folder when missing."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as out:
        out.write(json.dumps(entry, ensure_ascii=False) + '\n')


def read_jsonl(path):
    """Returns every JSON object line of a file, oldest first; bad lines are
    skipped and a missing file is empty."""
    text = read_text(path)
    if not text:
        return []
    entries = []
    for line in text.splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            entries.append(entry)
    return entries


def pid_alive(pid):
    """Returns whether a process with this id runs."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (OSError, OverflowError, TypeError, ValueError):
        return False
    return True


def take_lock(folder):
    """Takes <folder>/lock for this process (spec.md, Errors).

    One atomic take: the file is held with an exclusive flock from the
    moment it is opened until free_lock(), so no other process can read it
    half-written or take it at the same time, and the system lets go of it
    when the holder dies. A lock file left by a process that is gone (no
    flock, its pid not running) is taken over.

    Returns:
        The lock file's path, or None when a live process holds it.
    """
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, _LOCK_NAME)
    for _ in range(3):
        descriptor = os.open(path, os.O_CREAT | os.O_RDWR, 0o644)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(descriptor)
            return None
        try:
            same = os.fstat(descriptor).st_ino == os.stat(path).st_ino
        except OSError:
            same = False
        if not same:  # freed and removed while we opened it: open again
            os.close(descriptor)
            continue
        text = os.read(descriptor, 64).decode('utf-8', 'replace').strip()
        pid = int(text) if text.isdigit() else 0
        if pid and pid != os.getpid() and pid_alive(pid):
            os.close(descriptor)
            return None
        os.ftruncate(descriptor, 0)
        os.lseek(descriptor, 0, os.SEEK_SET)
        os.write(descriptor, str(os.getpid()).encode())
        _HELD[path] = descriptor
        return path
    return None


@contextlib.contextmanager
def held(path):
    """Holds an exclusive flock on a file for a short change, waiting for
    any other holder (the lock goes with the process if it dies)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    descriptor = os.open(path, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


def free_lock(path):
    """Frees a lock taken by take_lock(): removes the file, then lets go."""
    if path:
        try:
            os.remove(path)
        except OSError:
            pass
        descriptor = _HELD.pop(path, None)
        if descriptor is not None:
            os.close(descriptor)
