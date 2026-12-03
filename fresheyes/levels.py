"""The level of a cycle: light, medium or strong (v0.2 spec part 3).

Fixed when the cycle starts: the --level given, else the kind's
default_level, else the default_level setting; then raised to the floor of
level_rules (a rule applies when a work path matches one of its globs or one
of its words is in the request, whole word, any case). A level sets the
cycle's perspectives and runs (the kind's), its round cap and the shift of
every step's effort (the levels setting), never above high; the agent's
--model and --effort choices and the person's limits are laid over that
(choices.py).
"""

import copy
import re

from fresheyes import choices
from fresheyes import kinds

_EFFORTS = ('low', 'medium', 'high')


def _word_in(word, text):
    """Returns whether a word or phrase is in a text, whole, any case."""
    pattern = r'(?<!\w)' + re.escape(word) + r'(?!\w)'
    return re.search(pattern, text or '', re.IGNORECASE) is not None


def floor(rules, paths, request_text):
    """Returns the highest min of the level_rules that apply, or None."""
    found = None
    for rule in rules or []:
        if not isinstance(rule, dict) or rule.get('min') not in kinds.LEVELS:
            continue
        hit = any(kinds.matches(path, rule.get('paths') or [])
                  for path in paths) or any(
                      _word_in(word, request_text)
                      for word in rule.get('words') or [] if word)
        if hit and (found is None or
                    kinds.level_at_least(rule['min'], found)):
            found = rule['min']
    return found


def pick(given, kind, settings, paths, request_text):
    """Returns the level a new cycle runs at.

    Returns:
        (level, level_by, floor, warnings): level_by is agent, default or
        rule.

    Raises:
        ValueError: an unknown level.
    """
    if given is not None:
        level, level_by = given, 'agent'
    else:
        level = kind.get('default_level') or settings['default_level']
        level_by = 'default'
    if level not in kinds.LEVELS:
        raise ValueError(f'unknown level {level}: light, medium or strong')
    low = floor(settings.get('level_rules'), paths, request_text)
    warnings = []
    if low is not None and not kinds.level_at_least(level, low):
        warnings.append(f'raised to {low} by level_rules')
        level, level_by = low, 'rule'
    return level, level_by, low, warnings


def shift_effort(effort, shift):
    """Returns an effort moved shift steps on low, medium, high, clamped to
    that range, so high is never passed."""
    index = _EFFORTS.index(effort) if effort in _EFFORTS else 1
    return _EFFORTS[max(0, min(len(_EFFORTS) - 1, index + shift))]


def shifted_steps(steps, shift):
    """Returns the steps setting with every effort shifted (per-perspective
    discovery settings too)."""
    out = copy.deepcopy(steps)
    for conf in out.values():
        if not isinstance(conf, dict):
            continue
        if 'effort' in conf:
            conf['effort'] = shift_effort(conf['effort'], shift)
        for extra in (conf.get('perspectives') or {}).values():
            if isinstance(extra, dict) and 'effort' in extra:
                extra['effort'] = shift_effort(extra['effort'], shift)
    return out


def apply(cycle, level, every):
    """Sets a cycle's level: its perspectives, runs, pass bar items, round
    cap and step models and efforts (with cycle['step_warnings']).

    Args:
        cycle: The cycle (kind_def, checks, base_steps, choices, settings).
        level: The level.
        every: Every perspective by name, own included (kinds.with_own()).

    Raises:
        KindError: the kind's level lacks its request perspective, names an
            unknown perspective, or needs more than max_runs processes.
    """
    kind = cycle['kind_def']
    settings = cycle['settings']
    row = kinds.level_row(kind, level)
    names = list(row.get('perspectives', []))
    name = cycle['kind']
    if not any(one in names for one in kinds.REQUEST_PERSPECTIVES):
        raise kinds.KindError(f'kind {name}: level {level} has no request '
                              'perspective (intent, asked or quick)')
    missing = [one for one in names if one not in every]
    if missing:
        raise kinds.KindError(f'kind {name}: unknown perspective(s) '
                              f'{", ".join(missing)}')
    runs = {one: int(row.get('runs', 1)) for one in names}
    if cycle.get('checks'):
        names.append(kinds.OWN)
        runs[kinds.OWN] = 1
    total = sum(runs.values())
    if total > settings['max_runs']:
        raise kinds.KindError(
            f'kind {name}: level {level} needs {total} processes, more than '
            f'max_runs {settings["max_runs"]}')
    dials = settings['levels'][level]
    cycle['level'] = level
    cycle['perspectives'] = names
    cycle['runs'] = runs
    cycle['round_cap'] = int(dials['round_cap'])
    cycle['pass_bar']['items'] = [item['id'] for one in names
                                  for item in every[one]['items']]
    settings['steps'], cycle['step_warnings'] = choices.apply(
        shifted_steps(cycle['base_steps'], int(dials.get('effort_shift', 0))),
        cycle.get('choices'), settings)
