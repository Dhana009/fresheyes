"""fresheyes add-kind: adds a kind of review (spec.md, Adding a kind).

The agent asks the person which files, what to check and how strict, then
runs add-kind with the answers, so the person never edits a file. It writes
kinds/<name>.json and perspectives/<name>.md in the user's layer (or the
project's), runs fresheyes check, and removes both files again when the
check fails.
"""

import json
import os
import re

from fresheyes import check
from fresheyes import constants
from fresheyes import kinds
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import userconfig

_NAME = re.compile(r'^[a-z0-9][a-z0-9-]*$')
_MAX_CHECKS = 10


def _kind(name, paths, level):
    """Returns the kind file's content."""
    two = ['intent', name]
    return {'name': name, 'paths': list(paths), 'gate': 'on_request',
            'assumptions_from': None, 'request_from': None,
            'pass_blocking': 'Major',
            'levels': {'light': {'perspectives': two, 'runs': 1},
                       'medium': {'perspectives': two, 'runs': 1},
                       'strong': {'perspectives': two + ['harm'],
                                  'runs': 2}},
            'default_level': level or 'medium'}


def _perspective(name, checks):
    """Returns the perspective file's text: one item per question."""
    lines = ['---', f'name: {name}', 'version: 1', 'knowledge: []', '---',
             f'# Perspective: {name}', '',
             'The checks the person gave for this kind of work, one per '
             'item; judge each against every file of the work.', '']
    lines += [f'- {name}.{number}: {question.strip()}'
              for number, question in enumerate(checks, 1)]
    return '\n'.join(lines) + '\n'


def _refuse(name, paths, checks, level, settings):
    """Returns why the answers cannot make a kind, or None."""
    if not name or not _NAME.match(name):
        return (f'--name {name!r}: one lowercase word of letters, digits '
                'and "-"')
    if name in kinds.kinds(settings) or name in kinds.perspectives(settings) \
            or name == kinds.OWN:
        return f'the name {name} is taken; choose another'
    if not paths or any(not one.strip() for one in paths):
        return 'give at least one --paths pattern, such as **/notes/*.md'
    if not checks or any(not one.strip() for one in checks):
        return 'give at least one --check question, none empty'
    if len(checks) > _MAX_CHECKS:
        return f'at most {_MAX_CHECKS} --check questions'
    if level is not None and level not in kinds.LEVELS:
        return f'unknown level {level}: light, medium or strong'
    return None


def add(project_root, name, paths, checks, level=None, project=False):
    """Writes a new kind and its perspective, then checks them.

    Returns:
        (output, exit code): EXIT_DONE with the files written and the
        command that reviews a matching file, or EXIT_ERROR with the
        problems, nothing left written.
    """
    settings = settings_lib.load(project_root)
    problem = _refuse(name, paths, checks, level, settings)
    if problem:
        return ({'add_kind': name, 'ok': False, 'problems': [problem]},
                constants.EXIT_ERROR)
    folder = (os.path.join(project_root, *constants.PROJECT_LAYER_DIR)
              if project else state.user_dir())
    kind_path = os.path.join(folder, 'kinds', f'{name}.json')
    view_path = os.path.join(folder, 'perspectives', f'{name}.md')
    if os.path.exists(kind_path) or os.path.exists(view_path):
        return ({'add_kind': name, 'ok': False,
                 'problems': [f'the name {name} is taken; choose another']},
                constants.EXIT_ERROR)
    state.write_text(kind_path, json.dumps(_kind(name, paths, level),
                                           indent=2) + '\n')
    state.write_text(view_path, _perspective(name, checks))
    result = check.run(settings_lib.load(project_root), project_root)
    if not result['ok']:
        for path in (kind_path, view_path):
            os.remove(path)
        return ({'add_kind': name, 'ok': False,
                 'problems': result['problems']}, constants.EXIT_ERROR)
    return ({'add_kind': name, 'ok': True, 'files': [kind_path, view_path],
             'review': f'{userconfig.bin_command()} review <a file matching '
                       f'{" or ".join(paths)}>'}, constants.EXIT_DONE)
