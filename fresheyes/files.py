"""The files of one review: read, told text from not, hashed (spec part 1).

A review covers one or more files inside the project. A file is text when it
decodes as UTF-8 and holds no NUL byte; any other file is copied for reading
only. Work keeps both, by project-relative path.
"""

import hashlib
import os

from fresheyes import state


def is_text(data):
    """Returns whether bytes are text: UTF-8 with no NUL byte."""
    if b'\0' in data:
        return False
    try:
        data.decode('utf-8')
    except UnicodeDecodeError:
        return False
    return True


class Work:
    """The files of a review as they were read.

    Attributes:
        paths: The project-relative paths, in order.
        texts: {path: text} of the text files.
        binary: {path: bytes} of the other files.
    """

    def __init__(self, paths, texts, binary):
        self.paths = list(paths)
        self.texts = dict(texts)
        self.binary = dict(binary)

    def text_paths(self):
        """Returns the text files' paths, in order."""
        return [path for path in self.paths if path in self.texts]

    def lines(self):
        """Returns the text files' lines in all."""
        return sum(len(text.splitlines()) for text in self.texts.values())

    def file_hash(self, path):
        """Returns one file's fingerprint ('' for a file not in the work)."""
        if path in self.texts:
            data = self.texts[path].encode('utf-8')
        elif path in self.binary:
            data = self.binary[path]
        else:
            return ''
        return hashlib.sha256(data).hexdigest()

    def hashes(self):
        """Returns {path: fingerprint}."""
        return {path: self.file_hash(path) for path in self.paths}

    def hash(self):
        """Returns one fingerprint of every file, its path included."""
        whole = hashlib.sha256()
        for path in self.paths:
            whole.update(path.encode('utf-8') + b'\0')
            whole.update(self.file_hash(path).encode() + b'\0')
        return whole.hexdigest()

    def text(self, path):
        """Returns a text file's text ('' for any other path)."""
        return self.texts.get(path, '')

    def with_texts(self, texts):
        """Returns a new Work whose text files are replaced by texts."""
        return Work(self.paths, dict(self.texts, **texts), self.binary)


def read_bytes(path):
    """Returns a file's bytes, or None when it cannot be read."""
    try:
        with open(path, 'rb') as handle:
            return handle.read()
    except OSError:
        return None


def read(root, paths):
    """Reads files under a root folder.

    Args:
        root: The folder the paths are relative to.
        paths: Project-relative paths, '/' separated.

    Returns:
        A Work, or None when any file cannot be read.
    """
    texts, binary = {}, {}
    for path in paths:
        data = read_bytes(os.path.join(root, *path.split('/')))
        if data is None:
            return None
        if is_text(data):
            texts[path] = data.decode('utf-8')
        else:
            binary[path] = data
    return Work(paths, texts, binary)


def write(root, work, only=None):
    """Writes a Work's files under a root folder (text through a temporary
    file, so readers never see half a file).

    Args:
        root: The folder.
        work: The Work.
        only: The paths to write, or None for all.
    """
    for path in work.paths:
        if only is not None and path not in only:
            continue
        full = os.path.join(root, *path.split('/'))
        if path in work.texts:
            state.write_text(full, work.texts[path])
        else:
            state.write_bytes(full, work.binary[path])
