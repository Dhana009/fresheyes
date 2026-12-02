"""Kinds and perspectives: which work is which kind, and what it is checked for.

A kind file (defaults/kinds/<kind>.json) names its paths, gate, request and
assumption sections, pass_blocking, optional severities and by_size rows
(spec.md, Formats). A perspective file (defaults/perspectives/<name>.md) has a
front matter (name, version, knowledge) and a checklist of '- <id>: <question>'
lines; _common.md holds the role, rules and report shape all share.
A setting kinds.<kind>.<key> overrides one key of a kind file.
"""

import json
import os
import re

from fresheyes import settings as settings_lib
from fresheyes import state

COMMON = '_common'
_ITEM = re.compile(r'^- ([a-z0-9-]+\.[a-z0-9-]+): (.+)$')
_SEVERITIES_NAME = 'severities.json'
SEVERITY_ORDER = ('Nit', 'Major', 'Blocker')


class KindError(ValueError):
    """A kind or perspective file that cannot be used."""


def defaults_dir():
    """Returns the plugin's defaults/ folder."""
    return os.path.join(settings_lib.plugin_root(), 'defaults')


def glob_regex(pattern):
    """Returns a compiled regex for a project-relative glob.

    '**/' matches any folders (or none), '**' anything, '*' anything but
    '/', '?' one character but '/'.
    """
    out = []
    index = 0
    while index < len(pattern):
        if pattern.startswith('**/', index):
            out.append('(?:.*/)?')
            index += 3
        elif pattern.startswith('**', index):
            out.append('.*')
            index += 2
        elif pattern[index] == '*':
            out.append('[^/]*')
            index += 1
        elif pattern[index] == '?':
            out.append('[^/]')
            index += 1
        else:
            out.append(re.escape(pattern[index]))
            index += 1
    return re.compile('^' + ''.join(out) + '$')


def matches(path, patterns):
    """Returns whether a project-relative path matches any glob."""
    return any(glob_regex(pattern).match(path) for pattern in patterns)


def front_matter(text):
    """Splits a perspective or step file into (front matter dict, body).

    The front matter is the lines between two '---' lines at the top, each
    'key: value'; a value in [a, b] is a list.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        return {}, text
    meta = {}
    for end in range(1, len(lines)):
        line = lines[end]
        if line.strip() == '---':
            return meta, '\n'.join(lines[end + 1:]).lstrip('\n')
        key, _, value = line.partition(':')
        value = value.strip()
        if value.startswith('[') and value.endswith(']'):
            value = [part.strip() for part in value[1:-1].split(',')
                     if part.strip()]
        meta[key.strip()] = value
    raise KindError('front matter has no closing ---')


def read_perspective(path):
    """Returns a perspective as {name, version, knowledge, items, text}.

    Raises:
        KindError: the file is unreadable or two items share one id.
    """
    text = state.read_text(path)
    if text is None:
        raise KindError(f'perspective unreadable: {path}')
    meta, body = front_matter(text)
    items = []
    for line in body.splitlines():
        found = _ITEM.match(line.strip())
        if found:
            items.append({'id': found.group(1), 'question': found.group(2)})
    ids = [item['id'] for item in items]
    twice = sorted({one for one in ids if ids.count(one) > 1})
    if twice:
        raise KindError(f'{path}: item ids used twice: {", ".join(twice)}')
    knowledge = meta.get('knowledge') or []
    if isinstance(knowledge, str):
        knowledge = [knowledge]
    return {'name': meta.get('name') or os.path.splitext(
                os.path.basename(path))[0],
            'version': meta.get('version'), 'knowledge': knowledge,
            'items': items, 'text': text, 'body': body, 'path': path}


def layer_folders(settings):
    """Returns the folders that may hold kinds/ and perspectives/, lowest
    first (the plugin's defaults; phase 5 adds the other layers)."""
    del settings
    return [defaults_dir()]


def perspectives(settings):
    """Returns every perspective by name (later layers replace)."""
    found = {}
    for folder in layer_folders(settings):
        root = os.path.join(folder, 'perspectives')
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            if name.endswith('.md'):
                one = read_perspective(os.path.join(root, name))
                found[os.path.splitext(name)[0]] = one
    return found


def kinds(settings):
    """Returns every kind by name, with kinds.<kind>.<key> settings laid over.

    Raises:
        KindError: a kind file is not a JSON object.
    """
    found = {}
    for folder in layer_folders(settings):
        root = os.path.join(folder, 'kinds')
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            if not name.endswith('.json'):
                continue
            path = os.path.join(root, name)
            try:
                with open(path, encoding='utf-8') as handle:
                    kind = json.load(handle)
            except (OSError, ValueError) as error:
                raise KindError(f'kind unreadable: {path}: {error}') from error
            if not isinstance(kind, dict):
                raise KindError(f'kind is not an object: {path}')
            found[kind.get('name') or os.path.splitext(name)[0]] = kind
    for name, overrides in (settings.get('kinds') or {}).items():
        if name in found and isinstance(overrides, dict):
            found[name] = dict(found[name], **overrides)
    return found


def kind_for(target, settings):
    """Returns (name, kind) for a target.

    Raises:
        KindError: no kind's paths match it, or two kinds' paths do.
    """
    hits = [(name, kind) for name, kind in kinds(settings).items()
            if matches(target, kind.get('paths', []))]
    if not hits:
        raise KindError(f'unknown kind: no kind matches {target}')
    if len(hits) > 1:
        names = ', '.join(sorted(name for name, _ in hits))
        raise KindError(f'{target} matches two kinds: {names}')
    return hits[0]


def default_severities():
    """Returns defaults/severities.json."""
    return state.read_json(os.path.join(defaults_dir(), _SEVERITIES_NAME), {})


def severities(kind):
    """Returns a kind's severity definitions: its own, else the defaults."""
    own = kind.get('severities')
    return dict(own) if isinstance(own, dict) and own else \
        default_severities()


def size_row(kind, size):
    """Returns the first by_size row whose max_lines is at least size."""
    for row in kind.get('by_size', []):
        limit = row.get('max_lines')
        if limit is None or size <= limit:
            return row
    raise KindError(f'kind {kind.get("name")} has no size row for {size}')


def runs_of(row, settings):
    """Returns the runs per perspective for a size row."""
    if settings.get('runs_per_perspective') == 'always_3':
        return 3
    return int(row.get('runs', 1))


def at_or_above(severity, blocking):
    """Returns whether a severity is at or above the blocking one."""
    return (SEVERITY_ORDER.index(severity) >=
            SEVERITY_ORDER.index(blocking))
