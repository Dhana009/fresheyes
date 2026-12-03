"""The hub's values: the plugin.json userConfig fields the person set.

Claude Code hands a hook each stored userConfig value as
CLAUDE_PLUGIN_OPTION_<NAME>; a program the session runs through Bash does not
get them (checked in phase 1, BUILD-LOG.md). So every fresheyes hook that
Claude Code starts copies them into ~/.claude/fresheyes/userconfig.json, and
the settings read that file as the hub's layer (spec.md, On the hub), never as
the user's own settings.

Only values the person set count: a field equal to its default is read as
unset, so the hub's layer never resets what a registered plugin set.

Since v0.4.1 the hub shows four fields. A value the person set before on a
field v0.4.1 removed (defaults/legacy-userconfig.json) is still read: from a
hook's variables if Claude Code still gives it, else kept from
userconfig.json (Hyrum's Law). A value equal to its v0.4.0 default was no
choice of the person's and reads as unset: auto_review true (v0.4.0's
default) reads as unset, false as off.
"""

import json
import os
import shlex

from fresheyes import constants
from fresheyes import state

_MANIFEST = os.path.join('.claude-plugin', 'plugin.json')
_LEGACY = os.path.join('defaults', 'legacy-userconfig.json')
_TRUE = ('true', '1', 'yes', 'on')
_FALSE = ('false', '0', 'no', 'off')


def plugin_root():
    """Returns the plugin's root folder: the parent of this package."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bin_command():
    """Returns the front door as a session can run it: bin/fresheyes's full
    path (front-door.json's "bin"), shell-quoted. The bare word fresheyes is
    not on the session's PATH, so every command fresheyes shows uses this.
    """
    return shlex.quote(os.path.join(plugin_root(), 'bin', 'fresheyes'))


def fields():
    """Returns plugin.json's userConfig fields, by name."""
    path = os.path.join(plugin_root(), _MANIFEST)
    with open(path, encoding='utf-8') as handle:
        return json.load(handle).get('userConfig', {})


def legacy_fields():
    """Returns the fields v0.4.1 removed from the hub, by name, with their
    v0.4.0 type and default."""
    path = os.path.join(plugin_root(), _LEGACY)
    with open(path, encoding='utf-8') as handle:
        old = json.load(handle).get('fields', {})
    current = fields()
    return {name: field for name, field in old.items()
            if name not in current}


def _old_defaults():
    """Returns the v0.4.0 fields v0.4.1 changed, by name."""
    path = os.path.join(plugin_root(), _LEGACY)
    with open(path, encoding='utf-8') as handle:
        return json.load(handle).get('changed', {})


def _is_old_default(name, raw, changed):
    """Returns whether a raw value is a changed field's v0.4.0 default."""
    old = changed.get(name)
    if str(raw).strip().lower() in ('on', 'off'):
        return False  # v0.4.1's own choice; v0.4.0 booleans read true/false
    return bool(old) and _typed(raw, old) == old.get('default')


def known_fields():
    """Returns every field a stored value may belong to: today's and the
    removed ones."""
    return dict(legacy_fields(), **fields())


def _typed(raw, field):
    """Returns a raw variable's value in its field's type, or None when it
    cannot be read that way."""
    text = str(raw).strip()
    kind = field.get('type')
    if kind == 'boolean':
        if text.lower() in _TRUE:
            return True
        if text.lower() in _FALSE:
            return False
        return None
    if kind == 'number':
        try:
            number = float(text)
        except ValueError:
            return None
        if isinstance(field.get('default'), int) and number.is_integer():
            return int(number)
        return number
    options = field.get('options')
    if options and 'on' in options and 'off' in options:
        if text.lower() in ('true', '1', 'yes'):
            return 'on'
        if text.lower() in ('false', '0', 'no'):
            return 'off'
    if options and text not in options:
        return None
    return text


def from_environ(environ):
    """Returns the values the person set, read from a hook's variables.

    Args:
        environ: The hook's environment.

    Returns:
        {field name: typed value}, leaving out a field with no variable, one
        whose value cannot be read in its type, and one equal to its default.
    """
    values = {}
    changed = _old_defaults()
    for name, field in known_fields().items():
        raw = environ.get(constants.OPTION_PREFIX + name.upper())
        if raw is None or _is_old_default(name, raw, changed):
            continue
        value = _typed(raw, field)
        if value is None or value == field.get('default'):
            continue
        values[name] = value
    return values


def refresh(environ):
    """Writes the values a hook was given into userconfig.json, keeping a
    stored value of a removed field the variables no longer carry.

    Returns:
        The values written.
    """
    values = from_environ(environ)
    stored = read()
    for name in legacy_fields():
        if name in stored and name not in values:
            values[name] = stored[name]
    state.write_json(state.user_file(constants.USERCONFIG_NAME), values)
    return values


def read():
    """Returns userconfig.json's values, still checked against the fields."""
    stored = state.read_json(state.user_file(constants.USERCONFIG_NAME), {})
    known = known_fields()
    changed = _old_defaults()
    values = {}
    for name, value in stored.items():
        field = known.get(name)
        raw = json.dumps(value) if isinstance(value, bool) else value
        if field is None or _is_old_default(name, raw, changed):
            continue
        typed = _typed(raw, field)
        if typed is not None and typed != field.get('default'):
            values[name] = typed
    return values


def as_layer(values):
    """Returns hub values as a settings layer.

    <step>_model and <step>_effort become steps.<step>.model and .effort;
    every other field has its setting's own name.
    """
    layer = {}
    for name, value in values.items():
        step, _, part = name.rpartition('_')
        if step in constants.STEPS and part in ('model', 'effort'):
            layer.setdefault('steps', {}).setdefault(step, {})[part] = value
        else:
            layer[name] = value
    return layer
