"""Loads fresheyes' settings, layer over layer (spec.md, Settings).

Ported from truescribe's settings.py (MIT, same owner): the plugin's defaults
come first and every value that may change lives there
(defaults/settings.json). The layers, lowest first:

1. the plugin's defaults/;
2. the hub's values, only those the person set (userconfig.py);
3. the user's ~/.claude/fresheyes/settings.json.

Objects merge key by key and a later layer's lists replace. model_command is
trusted: only the defaults and the user's own file may set it.
"""

import copy
import os

from fresheyes import constants
from fresheyes import state
from fresheyes import userconfig

_DEFAULTS = os.path.join('defaults', constants.SETTINGS_NAME)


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


def user_layer():
    """Returns the user's own settings.json ({} when missing or broken)."""
    return state.read_json(os.path.join(state.user_dir(),
                                        constants.SETTINGS_NAME), {})


def load(project_root=None):
    """Returns the settings for one run.

    Args:
        project_root: The project's root folder (read by the project layer).

    Returns:
        A new dict: defaults, then the hub's layer, then the user's layer.
    """
    del project_root  # the project layer is phase 5's
    merged = defaults()
    hub = userconfig.as_layer(userconfig.read())
    hub.pop('model_command', None)
    merged = merge(merged, hub)
    merged = merge(merged, user_layer())
    return merged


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
