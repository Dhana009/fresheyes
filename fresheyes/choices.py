"""The model and effort each step runs on (spec.md, Model and effort).

The agent may choose per review with --model ROLE=MODEL and
--effort ROLE=EFFORT; the person sets the limits, max_model and max_effort.
A choice above a limit is refused, so the agent picks again within it; a
settings value above a limit is lowered to it, with a warning. The level's
effort shift moves settings efforts only (levels.py), never a choice.
"""

from fresheyes import constants

# The roles the agent names, and the step each one is.
ROLES = {'reviewers': 'discovery', 'fixer': 'fixer',
         'fix_checker': 'fix_checker', 'break_checker': 'break_checker',
         'cause_finder': 'cause_finder', 'synthesizer': 'synthesizer',
         'cause_checker': 'cause_checker'}
MODELS = ('haiku', 'sonnet', 'opus')
EFFORTS = ('low', 'medium', 'high')


def model_rank(name):
    """Returns a model's rank by the family word its name holds, or None."""
    text = str(name).lower()
    ranks = [rank for rank, word in enumerate(MODELS) if word in text]
    return ranks[-1] if ranks else None


def _limits(settings):
    """Returns (max_model, max_effort), read safely: an unknown limit reads
    as the most the owner allows (opus, high)."""
    model = settings.get('max_model')
    effort = settings.get('max_effort')
    return (model if model in MODELS else MODELS[-1],
            effort if effort in EFFORTS else constants.EFFORT_CAP)


def parse(pairs, flag):
    """Returns {step: value} from --model or --effort ROLE=VALUE pairs.

    Raises:
        ValueError: a pair not ROLE=VALUE, an unknown role, or an unknown
            effort.
    """
    chosen = {}
    for pair in pairs or []:
        role, sep, value = str(pair).partition('=')
        role, value = role.strip(), value.strip()
        if not sep or not value:
            raise ValueError(f'--{flag} takes ROLE={flag.upper()}, for '
                             f'example reviewers=opus; got {pair!r}')
        if role not in ROLES:
            raise ValueError(f'--{flag}: unknown role {role!r}: '
                             f'{", ".join(ROLES)}')
        if flag == 'effort' and value not in EFFORTS:
            raise ValueError(f'--effort: unknown effort {value!r}: '
                             f'{", ".join(EFFORTS)}')
        chosen[ROLES[role]] = value
    return chosen


def check(models, efforts, settings):
    """Refuses choices above the person's limits.

    Raises:
        ValueError: a model with no family word, or a choice above
            max_model or max_effort, naming the limit.
    """
    max_model, max_effort = _limits(settings)
    for step, model in (models or {}).items():
        rank = model_rank(model)
        if rank is None:
            raise ValueError(f'--model: {model!r} names no model family: '
                             f'{", ".join(MODELS)}')
        if rank > MODELS.index(max_model):
            raise ValueError(f'--model {_role(step)}={model} is above the '
                             f'limit max_model {max_model}; choose within it')
    for step, effort in (efforts or {}).items():
        if EFFORTS.index(effort) > EFFORTS.index(max_effort):
            raise ValueError(f'--effort {_role(step)}={effort} is above the '
                             f'limit max_effort {max_effort}; choose within '
                             'it')


def _role(step):
    """Returns the role name of a step."""
    return next(role for role, one in ROLES.items() if one == step)


def _cap(conf, where, limits, warnings):
    """Lowers one step's (or perspective's) model and effort to the limits.
    """
    max_model, max_effort = limits
    rank = model_rank(conf.get('model', ''))
    if 'model' in conf and (rank is None or
                            rank > MODELS.index(max_model)):
        warnings.append(f'{where} model {conf["model"]} lowered to '
                        f'{max_model} (max_model)')
        conf['model'] = max_model
    effort = conf.get('effort')
    if effort in EFFORTS and EFFORTS.index(effort) > \
            EFFORTS.index(max_effort):
        warnings.append(f'{where} effort {effort} lowered to {max_effort} '
                        '(max_effort)')
        conf['effort'] = max_effort


def apply(steps, chosen, settings):
    """Lays the agent's choices over the steps, then caps every value.

    Args:
        steps: The steps setting, efforts already shifted by the level; it
            is changed in place.
        chosen: The cycle's {"models": {step: model}, "efforts": {step:
            effort}}, or None.
        settings: The cycle's settings (max_model, max_effort).

    Returns:
        (steps, warnings): a warning for each settings value lowered.
    """
    chosen = chosen or {}
    for kind in ('model', 'effort'):
        for step, value in (chosen.get(kind + 's') or {}).items():
            conf = steps.setdefault(step, {})
            conf[kind] = value
            for extra in (conf.get('perspectives') or {}).values():
                if isinstance(extra, dict):
                    extra.pop(kind, None)
    limits = _limits(settings)
    warnings = []
    for step in constants.STEPS:
        conf = steps.get(step)
        if not isinstance(conf, dict):
            continue
        _cap(conf, step, limits, warnings)
        for name, extra in (conf.get('perspectives') or {}).items():
            if isinstance(extra, dict):
                _cap(extra, f'{step} {name}', limits, warnings)
    return steps, warnings
