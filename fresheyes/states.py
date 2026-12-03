"""The cycle's states and the person's rulings (spec.md, States).

Finding statuses: open, marked_fix, contested, fixed (final), ruled_away,
noted (a Nit; never blocks). The end of a checking round decides the next
state in the spec's order; a ruling typed by the person moves a waiting cycle
on, or changes one finding.
"""

PASSED = 'passed'
CLOSED = 'closed_unresolved'
REWRITTEN = 'rewritten'
ENDED = (PASSED, CLOSED, REWRITTEN)
WAITING = 'waiting_for_person'
FINDING = 'finding'
FIXING = 'fixing'
CHECKING = 'checking'
INCOMPLETE = 'incomplete'
LIVE = ('open', 'marked_fix', 'contested')
DONE = ('fixed', 'ruled_away')
_CYCLE_RULINGS = {
    'extra_round': ('round_cap',),
    'retry': ('reviewers_failed',),
    'more_room': ('fixer_budget',),
    'new_cycle': ('cycle_cap',),
    'close': None,
}
_FINDING_RULINGS = {'uphold': ('contested',), 'overrule': ('open',
                                                          'contested')}
RULINGS = tuple(_CYCLE_RULINGS) + tuple(_FINDING_RULINGS)


def blocking(findings):
    """Returns the findings that block (every one but the noted)."""
    return [f for f in findings if f['status'] != 'noted']


def all_done(findings):
    """Returns whether every blocking finding is fixed or ruled away."""
    return all(f['status'] in DONE for f in blocking(findings))


def cap(cycle):
    """Returns the cycle's round cap, plus one if the person granted it."""
    return cycle['round_cap'] + (1 if cycle.get('extra_round') else 0)


def wait(cycle, reason, now):
    """Moves a cycle to waiting_for_person."""
    cycle['state'] = WAITING
    cycle['waiting_reason'] = reason
    cycle['waiting_since'] = now
    cycle.setdefault('waits', []).append(reason)


def end_of_round(cycle, findings, now):
    """Sets the state at the end of a checking round, steps 1, 3, 4, 5 (the
    controller runs step 2, the cause finder, before this).

    Returns:
        The new state.
    """
    contested = [f for f in findings if f['status'] == 'contested']
    if all_done(findings) and not contested:
        cycle['state'] = PASSED
        cycle['ended_by'] = f'round_{cycle["round"]}'
    elif cycle['round'] >= cap(cycle):
        wait(cycle, 'round_cap', now)
    elif contested and all(f['status'] == 'contested'
                           for f in blocking(findings)
                           if f['status'] in LIVE):
        wait(cycle, 'contests', now)
    else:
        cycle['state'] = FIXING
    return cycle['state']


def go_on(cycle, findings):
    """After a ruling: once nothing the reason named still waits, the cycle
    goes to passed if step 1 holds; stays waiting while the cap is reached
    and no extra round was given; else goes to fixing."""
    if cycle['state'] != WAITING:
        return
    if any(f['status'] == 'contested' for f in findings):
        return
    if cycle['waiting_reason'] not in ('contests', 'round_cap'):
        return
    if all_done(findings):
        cycle['state'] = PASSED
        cycle['ended_by'] = 'person'
    elif cycle['round'] >= cap(cycle):
        cycle['waiting_reason'] = 'round_cap'
    else:
        cycle['state'] = FIXING
        cycle['waiting_reason'] = None


def apply_ruling(cycle, findings, on, ruling, incomplete_limit):
    """Applies one ruling to a cycle and its list, in place.

    Args:
        cycle: The cycle.
        findings: Its list.
        on: A finding id, or "cycle".
        ruling: One of RULINGS.
        incomplete_limit: The cycle's incomplete_limit.

    Returns:
        None when accepted, else why it was refused.
    """
    if cycle['state'] in ENDED:
        return f'cycle {cycle["cycle"]} has ended ({cycle["state"]})'
    if ruling in _FINDING_RULINGS:
        finding = next((f for f in findings if f['id'] == on), None)
        if finding is None:
            return f'no finding {on} in cycle {cycle["cycle"]}'
        if finding['status'] not in _FINDING_RULINGS[ruling]:
            return f'{ruling} does not fit a finding that is ' \
                   f'{finding["status"]}'
        finding['status'] = 'open' if ruling == 'uphold' else 'ruled_away'
        if ruling == 'uphold':
            finding['upheld'] = True  # the contest is lost (decide)
        go_on(cycle, findings)
        return None
    if ruling not in _CYCLE_RULINGS:
        return f'unknown ruling {ruling}'
    if on != 'cycle':
        return f'{ruling} is a ruling on the cycle, not on {on}'
    reasons = _CYCLE_RULINGS[ruling]
    if cycle['state'] != WAITING or (reasons and cycle['waiting_reason']
                                     not in reasons):
        return f'{ruling} does not fit a cycle that is {cycle["state"]}' + (
            f' ({cycle["waiting_reason"]})' if cycle['state'] == WAITING
            else '')
    if ruling == 'close':
        cycle['state'] = CLOSED
        cycle['ended_by'] = 'person'
    elif ruling == 'extra_round':
        if cycle.get('extra_round'):
            return 'extra_round was already given in this cycle'
        cycle['extra_round'] = True
        go_on(cycle, findings)
    elif ruling in ('retry', 'more_room'):
        if ruling == 'more_room':
            cycle['more_room'] = cycle.get('more_room', 0) + 1
        cycle['state'] = INCOMPLETE
        cycle['waiting_reason'] = None
        cycle['incomplete_tries'] = max(0, incomplete_limit - 1)
    elif ruling == 'new_cycle':
        cycle['state'] = FINDING
        cycle['waiting_reason'] = None
        cycle['cap_reset'] = True
    return None
