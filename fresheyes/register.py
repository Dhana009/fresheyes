"""fresheyes register <folder>: another plugin adds its folder as a settings
layer (spec.md, Settings). Called from that plugin's SessionStart hook.

plugins.json keeps the layers in the order they were first registered; the
same folder is kept once. The plugin's name is the folder's parent when the
folder is named fresheyes, else the folder's own name.
"""

import os

from fresheyes import constants
from fresheyes import state


def register(folder):
    """Adds a folder as a layer; returns plugins.json's contents.

    Raises:
        ValueError: the folder does not exist.
    """
    real = os.path.realpath(os.path.expanduser(folder))
    if not os.path.isdir(real):
        raise ValueError(f'not a folder: {folder}')
    name = os.path.basename(real)
    if name == 'fresheyes':
        name = os.path.basename(os.path.dirname(real))
    path = state.user_file(constants.PLUGINS_NAME)
    data = state.read_json(path, {})
    layers = [one for one in data.get('layers', []) if isinstance(one, dict)]
    if not any(one.get('folder') == real for one in layers):
        layers.append({'plugin': name, 'folder': real})
    data = {'layers': layers}
    state.write_json(path, data)
    return data
