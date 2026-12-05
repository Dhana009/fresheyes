"""The pilot's money limit (v0.5 design.md part 9, Money; the pilot form).

Each review has a limit by level (setting money_limit_usd, read live so a
raised limit counts at the next review). Before each step code adds up what
the review has spent, every cycle and round, and starts no step when that is
at or over the limit; each step started gets --max-budget-usd equal to what is left,
shared equally by the steps of one wave. Only with pilot_causes.
"""

from fresheyes import settings as settings_lib


def limit(store, cycle):
    """Returns the cycle's limit in USD, or None (no pilot, no limit)."""
    if not (cycle.get('settings') or {}).get('pilot_causes'):
        return None
    live = settings_lib.load(store.project_root)
    value = (live.get('money_limit_usd') or {}).get(cycle.get('level'))
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def spent(store, number=None):
    """Returns what the review has spent so far, in USD: every cycle and
    round of it (a new cycle never resets it; design part 9, "a limit per
    review"), and what this call spent and has not recorded yet. number is
    kept for callers and not used."""
    del number
    total = sum(float(one.get('cost_usd') or 0) for one in store.records())
    return total + float(store.spent.get('cost_usd') or 0)


def by_step(store, number=None):
    """Returns {step: USD} the review has spent, every cycle of it."""
    del number
    steps = {}
    for one in store.records() + [store.spent]:
        for step, usd in (one.get('by_step') or {}).items():
            steps[step] = steps.get(step, 0.0) + float(usd)
    return steps


def summary(store, cycle):
    """Returns {"spent", "limit", "by_step"} for the report, or None."""
    most = limit(store, cycle)
    if most is None:
        return None
    return {'spent': spent(store, cycle['cycle']), 'limit': most,
            'by_step': by_step(store, cycle['cycle'])}
