"""Kinds and perspectives: which work is which kind, and what it is checked for.

A kind file (defaults/kinds/<kind>.json) names its paths, gate, request and
assumption sections, pass_blocking, optional severities, its levels (the
perspectives and runs of light, medium and strong) and default_level (v0.2
spec parts 2 and 3). A kind with paths [] is never matched by a path: the
any kind, used by review --work. A perspective file
(defaults/perspectives/<name>.md) has a front matter (name, version,
knowledge) and a checklist of '- <id>: <question>' lines; _common.md holds
the role, rules and report shape all share. A setting kinds.<kind>.<key>
overrides one key of a kind file.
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
LEVELS = ('light', 'medium', 'strong')
ANY = 'any'
OWN = 'own'
# The request perspectives: every level of a kind holds one of them, and with
# no request their items are not judged (and quick's asked item).
REQUEST_PERSPECTIVES = ('intent', 'asked', 'quick')
_REQUEST_ITEMS = ('quick.asked',)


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
    quoting = meta.get('quotes_request') or []
    if quoting == 'true':
        quoting = ids
    elif isinstance(quoting, str):
        quoting = []
    return {'name': meta.get('name') or os.path.splitext(
                os.path.basename(path))[0],
            'version': meta.get('version'), 'knowledge': knowledge,
            'quotes_request': [one for one in quoting if one in ids],
            'items': items, 'text': text, 'body': body, 'path': path}


def layer_folders(settings):
    """Returns the layer folders, lowest first: [{"source", "folder",
    "power"}] (settings.load())."""
    layers = (settings.get(settings_lib.LAYERS) or {}).get('folders')
    return layers or [{'source': 'defaults', 'folder': defaults_dir(),
                       'power': settings_lib.FULL}]


def _files(folder, sub, suffix):
    """Returns the sorted files of one layer's sub-folder with a suffix."""
    root = os.path.join(folder, sub)
    if not os.path.isdir(root):
        return []
    return [os.path.join(root, name) for name in sorted(os.listdir(root))
            if name.endswith(suffix)]


def _layered(settings, sub, suffix, read, ignored):
    """Returns {name: item} over every layer: a full layer replaces a name;
    an add-only layer may only add new names."""
    found = {}
    for layer in layer_folders(settings):
        for path in _files(layer['folder'], sub, suffix):
            item = read(path)
            name = (item.get('name') if isinstance(item, dict) else None) \
                or os.path.splitext(os.path.basename(path))[0]
            if name in found and layer['power'] != settings_lib.FULL:
                base = os.path.basename(path)
                ignored.append(f'{layer["source"]}: {sub}/{base} (it may add '
                               f'new names, not replace {name})')
                continue
            found[name] = item
    return found


def perspectives(settings, ignored=None):
    """Returns every perspective by name over the layers."""
    return _layered(settings, 'perspectives', '.md', read_perspective,
                    [] if ignored is None else ignored)


def _read_kind(path):
    """Returns one kind file.

    Raises:
        KindError: it is unreadable or not a JSON object.
    """
    try:
        with open(path, encoding='utf-8') as handle:
            kind = json.load(handle)
    except (OSError, ValueError) as error:
        raise KindError(f'kind unreadable: {path}: {error}') from error
    if not isinstance(kind, dict):
        raise KindError(f'kind is not an object: {path}')
    return kind


def _levels_add(old_levels, new_levels):
    """Returns whether new levels only add: the same level names, each with
    every old perspective and at least the old runs."""
    if not isinstance(new_levels, dict) or set(new_levels) != set(
            old_levels):
        return False
    for name, old in old_levels.items():
        new = new_levels[name]
        if not isinstance(new, dict):
            return False
        if not set(old.get('perspectives', [])) <= set(
                new.get('perspectives', [])):
            return False
        if int(new.get('runs', 0)) < int(old.get('runs', 1)):
            return False
    return True


def level_at_least(level, other):
    """Returns whether a level is at or above another."""
    return LEVELS.index(level) >= LEVELS.index(other)


def _add_to_kind(kind, overrides, source, ignored):
    """Lays an add-only layer's overrides on one kind."""
    kind = dict(kind)
    for key, value in overrides.items():
        if key == 'deny_paths' and isinstance(value, list):
            kind['deny_paths'] = list(kind.get('deny_paths', [])) + [
                one for one in value if one not in kind.get('deny_paths', [])]
        elif key == 'pass_blocking' and value == 'Major':
            kind['pass_blocking'] = 'Major'
        elif key == 'levels' and _levels_add(kind.get('levels', {}), value):
            kind['levels'] = value
        elif (key == 'default_level' and value in LEVELS and
              level_at_least(value, kind.get('default_level') or 'light')):
            kind['default_level'] = value
        else:
            ignored.append(f'{source}: kinds.{kind.get("name")}.{key} (it '
                           'may only add to a review)')
    return kind


def kinds(settings, ignored=None):
    """Returns every kind by name, with each layer's kinds.<kind>.<key>
    settings laid over (an add-only layer only adds).

    Raises:
        KindError: a kind file is not a JSON object.
    """
    ignored = [] if ignored is None else ignored
    found = _layered(settings, 'kinds', '.json', _read_kind, ignored)
    layers = (settings.get(settings_lib.LAYERS) or {}).get('kinds')
    if layers is None:
        layers = [{'source': 'settings', 'power': settings_lib.FULL,
                   'overrides': settings.get('kinds') or {}}]
    for layer in layers:
        for name, overrides in layer['overrides'].items():
            if name not in found or not isinstance(overrides, dict):
                continue
            if layer['power'] == settings_lib.FULL:
                found[name] = dict(found[name], **overrides)
            else:
                found[name] = _add_to_kind(found[name], overrides,
                                           layer['source'], ignored)
    return found


def ignored_settings(settings):
    """Returns every setting and file a layer set but may not: the settings
    layers' and the kinds' and perspectives'."""
    found = list((settings.get(settings_lib.LAYERS) or {}).get('ignored', []))
    kinds(settings, found)
    perspectives(settings, found)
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


def level_row(kind, level):
    """Returns a kind's {"perspectives", "runs"} for a level.

    Raises:
        KindError: the kind has no such level.
    """
    row = (kind.get('levels') or {}).get(level)
    if not isinstance(row, dict):
        raise KindError(f'kind {kind.get("name")} has no level {level}')
    return row


def quoting_items(every):
    """Returns the items whose findings must quote the person's words: those
    of perspectives whose front matter says quotes_request (true for all
    their items, or a list of item ids; v0.4 plan, design 5)."""
    found = set()
    for perspective in every.values():
        found.update(perspective.get('quotes_request') or [])
    return found


def is_request_item(item):
    """Returns whether an item is judged only against a request."""
    return (item.split('.', 1)[0] in ('intent', 'asked') or
            item in _REQUEST_ITEMS)


def with_own(every, checks):
    """Returns the perspectives with own built from the --check lines.

    own's text comes from its file (defaults/perspectives/own.md); its items
    are own.1, own.2... in the order given.
    """
    if not checks:
        return every
    base = dict(every.get(OWN) or {'name': OWN, 'version': None,
                                    'knowledge': [], 'text': '', 'body': '',
                                    'path': None})
    base['items'] = [{'id': f'{OWN}.{number}', 'question': question}
                     for number, question in enumerate(checks, 1)]
    return dict(every, **{OWN: base})


def at_or_above(severity, blocking):
    """Returns whether a severity is at or above the blocking one."""
    return (SEVERITY_ORDER.index(severity) >=
            SEVERITY_ORDER.index(blocking))
