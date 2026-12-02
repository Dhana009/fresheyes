"""fresheyes check: are the kind and perspective files usable? (spec.md).

Refuses two items with one id, a size row without intent, a size row needing
more than max_runs processes, a size row naming an unknown perspective, a
perspective that names a knowledge page the plugin does not ship, and a
project file two kinds' paths match (naming both kinds).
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
    for row in kind.get('by_size', []):
        names = row.get('perspectives', [])
        if 'intent' not in names:
            problems.append(f'kind {name}: the size row up to '
                            f'{row.get("max_lines")} lines has no intent')
        unknown = [one for one in names if one not in every]
        if unknown:
            problems.append(f'kind {name}: unknown perspective(s) '
                            f'{", ".join(unknown)}')
        runs = kinds.runs_of(row, settings)
        if len(names) * runs > settings['max_runs']:
            problems.append(f'kind {name}: the size row up to '
                            f'{row.get("max_lines")} lines needs '
                            f'{len(names) * runs} processes, more than '
                            f'max_runs {settings["max_runs"]}')
    if not kind.get('by_size'):
        problems.append(f'kind {name}: no size rows')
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
