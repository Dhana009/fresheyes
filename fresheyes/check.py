"""fresheyes check: are the kind and perspective files usable? (spec.md).

Refuses two items with one id, a level without the kind's request
perspective (intent, asked or quick), a level whose perspectives x runs
exceed max_runs, a level naming an unknown perspective, a kind with no
levels or a default_level it lacks, a perspective that names a knowledge
page the plugin does not ship, and a project file two kinds' paths match
(naming both kinds).
"""

import os

from fresheyes import kinds
from fresheyes import settings as settings_lib

_SKIP = ('.git', '.fresheyes', 'node_modules', '__pycache__', '.venv')


def _pages_missing(perspective):
    """Returns the knowledge pages a perspective names that do not exist."""
    root = os.path.join(settings_lib.plugin_root(), 'knowledge',
                        'reviewing-work')
    return [page for page in perspective['knowledge']
            if not os.path.isfile(os.path.join(root, f'{page}.md'))]


def _kind_problems(name, kind, every, settings):
    """Returns one kind's problems."""
    problems = []
    rows = kind.get('levels') or {}
    for level in kinds.LEVELS:
        row = rows.get(level)
        if not isinstance(row, dict):
            problems.append(f'kind {name}: no level {level}')
            continue
        names = row.get('perspectives', [])
        if not any(one in names for one in kinds.REQUEST_PERSPECTIVES):
            problems.append(f'kind {name}: level {level} has no request '
                            'perspective (intent, asked or quick)')
        unknown = [one for one in names if one not in every]
        if unknown:
            problems.append(f'kind {name}: unknown perspective(s) '
                            f'{", ".join(unknown)}')
        runs = int(row.get('runs', 1))
        if len(names) * runs > settings['max_runs']:
            problems.append(f'kind {name}: level {level} needs '
                            f'{len(names) * runs} processes, more than '
                            f'max_runs {settings["max_runs"]}')
    default = kind.get('default_level')
    if default is not None and default not in kinds.LEVELS:
        problems.append(f'kind {name}: default_level {default} is not a '
                        'level')
    return problems


def _overlaps(project_root, every_kind):
    """Returns a problem for each project file two kinds match."""
    problems = []
    if not project_root or not os.path.isdir(project_root):
        return problems
    for root, folders, names in os.walk(project_root):
        folders[:] = [name for name in folders if name not in _SKIP]
        for name in names:
            path = os.path.relpath(os.path.join(root, name),
                                   project_root).replace(os.sep, '/')
            hits = sorted(kind_name for kind_name, kind in every_kind.items()
                          if kinds.matches(path, kind.get('paths', [])))
            if len(hits) > 1:
                problems.append(f'{path} matches two kinds: '
                                f'{", ".join(hits)}')
    return problems


def run(settings, project_root):
    """Checks every kind and perspective; returns the output dict."""
    problems = []
    try:
        every = kinds.perspectives(settings)
        every_kind = kinds.kinds(settings)
    except kinds.KindError as error:
        return {'check': 'kinds', 'ok': False, 'problems': [str(error)],
                'kinds': []}
    for name, perspective in every.items():
        missing = _pages_missing(perspective)
        if missing:
            problems.append(f'perspective {name}: knowledge page(s) missing: '
                            f'{", ".join(missing)}')
    for name, kind in every_kind.items():
        problems.extend(_kind_problems(name, kind, every, settings))
    problems.extend(_overlaps(project_root, every_kind))
    return {'check': 'kinds', 'ok': not problems, 'problems': problems,
            'kinds': sorted(every_kind),
            'ignored': kinds.ignored_settings(settings)}
