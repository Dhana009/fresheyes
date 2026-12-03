"""Loads fresheyes' settings, layer over layer (spec.md, Settings).

Ported from truescribe's settings.py (MIT, same owner): the plugin's defaults
come first and every value that may change lives there
(defaults/settings.json). The layers, lowest first:

1. the plugin's defaults/;
2. each registered plugin's folder, in the order of plugins.json;
3. the hub's values, only those the person set (userconfig.py);
4. the user's ~/.claude/fresheyes/;
5. the project's <project>/.claude/fresheyes/.

Each layer folder may hold settings.json, kinds/<kind>.json and
perspectives/<name>.md. The defaults, the hub and the user may set anything
they hold: objects merge key by key and lists replace. Registered plugins and
the project only add (G5): they may raise max_runs, add to secret_patterns
and level_rules, raise default_level, and through kinds.<kind> add to
deny_paths, raise pass_blocking to Major, add perspectives or runs to levels
and raise default_level (kinds.py checks those); anything else
they set is ignored and listed in settings['_layers']['ignored'] for the
report. model_command is trusted: only the defaults and the user may set it.
"""

import copy
import os

from fresheyes import constants
from fresheyes import state
from fresheyes import userconfig

_DEFAULTS = os.path.join('defaults', constants.SETTINGS_NAME)
FULL = 'full'
ADD = 'add'
LAYERS = '_layers'
_LEVELS = ('light', 'medium', 'strong')


def plugin_root():
    """Returns the plugin's root folder."""
    return userconfig.plugin_root()


def defaults():
    """Returns the plugin's default settings.

    Raises:
        ValueError: defaults/settings.json is missing or not an object.
    """
    path = os.path.join(plugin_root(), _DEFAULTS)
    data = state.read_json(path, {})
    if not data:
        raise ValueError(f'fresheyes defaults unreadable: {path}')
    return data


def merge(base, layer):
    """Returns base with layer laid over it: objects key by key, anything
    else (lists included) replaced. Neither argument is changed."""
    merged = copy.deepcopy(base)
    for key, value in layer.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def registered():
    """Returns plugins.json's layers: [{"plugin", "folder"}]."""
    data = state.read_json(state.user_file(constants.PLUGINS_NAME), {})
    layers = data.get('layers')
    return [one for one in layers or [] if isinstance(one, dict) and
            isinstance(one.get('folder'), str)]


def folders(project_root):
    """Returns the layer folders, lowest first: [{"source", "folder",
    "power"}]; the hub has no folder."""
    found = [{'source': 'defaults',
              'folder': os.path.join(plugin_root(), 'defaults'),
              'power': FULL}]
    for one in registered():
        found.append({'source': f'plugin {one.get("plugin", "?")}',
                      'folder': one['folder'], 'power': ADD})
    found.append({'source': 'user', 'folder': state.user_dir(),
                  'power': FULL})
    if project_root:
        found.append({'source': 'project',
                      'folder': os.path.join(project_root,
                                             *constants.PROJECT_LAYER_DIR),
                      'power': ADD})
    return found


def _add_only(merged, layer, source, ignored):
    """Lays an add-only layer over merged; what it may not set is ignored.

    Returns:
        (merged, the layer's kinds overrides for kinds.py to check).
    """
    for key, value in layer.items():
        if key == 'max_runs' and isinstance(value, int) and \
                value >= merged['max_runs']:
            merged['max_runs'] = value
        elif key == 'secret_patterns' and isinstance(value, list):
            merged['secret_patterns'] = merged['secret_patterns'] + [
                one for one in value if one not in merged['secret_patterns']]
        elif key == 'level_rules' and isinstance(value, list):
            merged['level_rules'] = merged['level_rules'] + [
                one for one in value if one not in merged['level_rules']]
        elif (key == 'default_level' and value in _LEVELS and
              _LEVELS.index(value) >= _LEVELS.index(merged['default_level'])):
            merged['default_level'] = value
        elif key == 'kinds' and isinstance(value, dict):
            continue
        else:
            ignored.append(f'{source}: {key} (a {source.split()[0]} layer '
                           'may only add to a review)')
    kinds = layer.get('kinds')
    return merged, kinds if isinstance(kinds, dict) else {}


def load(project_root=None):
    """Returns the settings for one run.

    Args:
        project_root: The project's root folder (its layer is read).

    Returns:
        A new dict: the merged settings, plus settings['_layers']: the layer
        folders, each layer's kinds overrides with its power, and what was
        ignored.
    """
    merged = defaults()
    ignored = []
    kind_layers = [{'source': 'defaults', 'power': FULL,
                    'overrides': merged.get('kinds') or {}}]
    layer_list = folders(project_root)
    for layer in layer_list[1:]:
        if layer['source'] == 'user':
            hub = userconfig.as_layer(userconfig.read())
            hub.pop('model_command', None)
            merged = merge(merged, hub)
        values = state.read_json(os.path.join(layer['folder'],
                                              constants.SETTINGS_NAME), {})
        if layer['power'] == FULL:
            merged = merge(merged, values)
            kind_layers.append({'source': layer['source'], 'power': FULL,
                                'overrides': values.get('kinds') or {}})
        else:
            merged, kinds = _add_only(merged, values, layer['source'],
                                      ignored)
            kind_layers.append({'source': layer['source'], 'power': ADD,
                                'overrides': kinds})
    merged[LAYERS] = {'folders': layer_list, 'kinds': kind_layers,
                      'ignored': ignored}
    return merged


def auto_review(settings):
    """Returns the automatic review's mode: 'on', 'ask' or 'off'.

    v0.4.0's true and false read as 'on' and 'off' (spec.md, Automatic
    review); anything unknown reads as 'ask', which never runs a review the
    person did not agree to.
    """
    value = settings.get('auto_review')
    if value is True or str(value).lower() in ('true', 'on'):
        return 'on'
    if value is False or str(value).lower() in ('false', 'off'):
        return 'off'
    return 'ask'


def step(settings, name, perspective=None):
    """Returns {'model', 'effort'} for one step.

    The discovery step may be set per perspective under
    steps.discovery.perspectives.<name>.
    """
    steps = settings.get('steps', {})
    conf = dict(steps.get(name, {}))
    if perspective:
        extra = conf.pop('perspectives', {}) or {}
        conf.update(extra.get(perspective, {}))
    conf.pop('perspectives', None)
    return conf
