"""One finished cycle's measures: its cycle_end line in the log, and the
earlier reviews it shows missed something (v0.2 spec part 5).

The line holds the level and who set it, why, what started the review, the
rounds, how it ended, the findings by severity, the contests and overrules,
the processes, the time and the cost (the sum of total_cost_usd over the
cycle's processes; null when no reply gave one, with cost_missing counting
the replies without). missed_from names each earlier passed cycle, within
missed_window_days, whose work shared a file with this one where this
cycle's round 1 found a Blocker or Major on a quoted line that was in that
earlier cycle's last copy, unchanged.
"""

import datetime

from fresheyes import kinds
from fresheyes import log
from fresheyes import merge
from fresheyes import store as store_lib

_MISSED = ('Blocker', 'Major')


def _seconds_since(stamp):
    """Returns whole seconds from an ISO time to now (0 if unreadable)."""
    try:
        then = datetime.datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return 0
    now = datetime.datetime.now(datetime.timezone.utc)
    return max(0, int((now - then).total_seconds()))


def _line_text(work, path, line):
    """Returns one line of a text file of a copy, or None."""
    if work is None or path not in work.texts or not line:
        return None
    lines = work.texts[path].splitlines()
    return lines[line - 1] if 0 < line <= len(lines) else None


def missed_from(store, cycle, findings):
    """Returns [{"id", "cycle", "level"}] of the earlier passed cycles this
    cycle's round 1 shows missed a Blocker or Major (see the module
    docstring)."""
    window = cycle['settings'].get('missed_window_days', 14)
    mine = set(cycle.get('paths') or store.paths())
    found = [f for f in findings if f.get('round') == 1 and
             f['severity'] in _MISSED and f.get('quote') and
             (f.get('location') or {}).get('file') in mine]
    if not found:
        return []
    round_one = store.read_copy(cycle['cycle'], 1)
    try:
        started = datetime.datetime.fromisoformat(cycle['started_at'])
    except (KeyError, TypeError, ValueError):
        return []
    hits = []
    for entry in log.read(window):
        if (entry.get('event') != 'cycle_end' or
                entry.get('state') != 'passed' or
                entry.get('project') != store.project_root or
                (entry.get('id') == store.target and
                 entry.get('cycle') == cycle['cycle'])):
            continue
        when = log.stamp(entry)
        shared = mine & set(entry.get('paths') or [])
        if when is None or when > started or not shared:
            continue
        earlier = store_lib.Store(store.project_root, entry['id'])
        old = earlier.read_cycle(entry['cycle']) or {}
        last = earlier.read_copy(entry['cycle'], old.get('last_round', 1))
        if last is None:
            continue
        for finding in found:
            path = finding['location']['file']
            text = _line_text(round_one, path, finding['location'].get(
                'line'))
            if (path in shared and path in last.texts and text is not None
                    and text in last.texts[path].splitlines() and
                    merge.normalise(finding['quote']) in
                    merge.normalise(last.texts[path])):
                hits.append({'id': entry['id'], 'cycle': entry['cycle'],
                             'level': entry.get('level')})
                break
    return hits


def cycle_end(store, cycle):
    """Writes one finished cycle's cycle_end line to the log; returns it."""
    number = cycle['cycle']
    findings = store.read_list(number)
    records = [one for one in store.records() if one.get('cycle') == number]
    processes = sum(one.get('processes', 0) for one in records)
    missing = sum(one.get('cost_missing', 0) for one in records)
    cost = sum(one.get('cost_usd', 0.0) for one in records)
    blocking = cycle['pass_bar'].get('blocking', 'Major')
    contested = {one.get('finding') for one in
                 store.read(number, store_lib.DECISIONS)
                 if one.get('mark') == 'contest'}
    found = {severity: 0 for severity in ('Blocker', 'Major', 'Nit')}
    for finding in findings:
        found[finding['severity']] = found.get(finding['severity'], 0) + 1
    return log.append(
        'cycle_end', project=store.project_root, id=store.target,
        cycle=number, kind=cycle.get('kind'), level=cycle.get('level'),
        level_by=cycle.get('level_by'), level_asked=cycle.get('level_asked'),
        why=cycle.get('why'), started_by=cycle.get('started_by', 'request'),
        after_ask=bool(cycle.get('after_ask')),
        files=len(cycle.get('paths') or store.paths()),
        paths=list(cycle.get('paths') or store.paths()),
        text_lines=cycle.get('text_lines'),
        rounds=cycle.get('last_round', cycle.get('round')),
        state=cycle['state'], ended_by=cycle.get('ended_by'),
        waits=list(cycle.get('waits') or []), found=found,
        round1_blocking=sum(1 for f in findings if f.get('round') == 1 and
                            kinds.at_or_above(f['severity'], blocking)),
        fixed=sum(1 for f in findings if f['status'] == 'fixed'),
        contested=len(contested),
        upheld=sum(1 for f in findings if f.get('upheld')),
        overruled=sum(1 for f in findings if f['status'] == 'ruled_away'),
        late_finds=len(cycle.get('late') or []), processes=processes,
        seconds=_seconds_since(cycle.get('started_at')),
        cost_usd=(None if processes and missing >= processes
                  else round(cost, 6)),
        cost_missing=missing,
        missed_from=missed_from(store, cycle, findings))
