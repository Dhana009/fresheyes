"""The weekly report: what the reviews cost, caught and missed, and what to
change (v0.2 spec part 5).

Read from the log lines alone (log.py) of the last report_every_days (or
--days), written to ~/.claude/fresheyes/reports/<YYYY-MM-DD>.md: the totals,
then per level the reviews and who set the level, the over-picked share, the
missed count ("X missed of Y looked at again", and how many were never looked
at again, beside the too_little answers), the noisy share, the cost per
review and per blocking finding fixed, and the worth answers; then each rule
of defaults/report-rules.json with its number, marked when it trips; then the
closing note. The SessionStart hook writes one when the newest is older than
report_every_days and the log has lines since, and sends one notice.
"""

import datetime
import json
import os

from fresheyes import kinds
from fresheyes import log
from fresheyes import notices
from fresheyes import report as report_lib
from fresheyes import state

REPORTS = 'reports'
_RULES = 'report-rules.json'
_TRIP = '\u26a0'
_NOTE = ('missed counts only problems a later fresheyes review found. Before '
         'lowering a level because missed is low, check how many of its '
         'reviews were looked at again.')
_SHOWN_BY = ('agent', 'default', 'rule', 'person')


def reports_dir():
    """Returns ~/.claude/fresheyes/reports."""
    return state.user_file(REPORTS)


def _share(part, whole):
    """Returns part / whole, or None when whole is 0."""
    return round(part / whole, 3) if whole else None


def _within(later, earlier, days):
    """Returns whether a later line is after an earlier one, by at most
    days."""
    one, other = log.stamp(later), log.stamp(earlier)
    return (one is not None and other is not None and other < one <=
            other + datetime.timedelta(days=days))


def _looked_again(entry, ends, window):
    """Returns whether a later cycle reviewed a passed cycle's files within
    the window."""
    paths = set(entry.get('paths') or [])
    return any(other is not entry and
               other.get('project') == entry.get('project') and
               paths & set(other.get('paths') or []) and
               _within(other, entry, window) for other in ends)


def measures(lines, window):
    """Returns the report's numbers from log lines.

    Returns:
        {"totals": {...}, "levels": {level: {...}}, "metrics": {name:
        value or None}}.
    """
    ends = [one for one in lines if one.get('event') == 'cycle_end']
    asks = sum(1 for one in lines if one.get('event') == 'ask')
    unanswered = sum(1 for one in lines if one.get('event') == 'ask_passed')
    declined = sum(1 for one in lines if one.get('event') == 'ask_declined')
    passed_asks = unanswered + declined
    worth = {(one.get('project'), one.get('id'), one.get('cycle')):
             one.get('answer') for one in lines
             if one.get('event') == 'worth'}
    missed = {(end.get('project'), one.get('id'), one.get('cycle'))
              for end in ends for one in end.get('missed_from') or []}
    known = [one['cost_usd'] for one in ends
             if isinstance(one.get('cost_usd'), (int, float))]
    totals = {
        'asks': asks, 'asks_passed': passed_asks,
        'asks_declined': declined, 'asks_unanswered': unanswered,
        'reviews': len(ends),
        'after_ask': sum(1 for one in ends if one.get('after_ask')),
        'passed': sum(1 for one in ends if one.get('state') == 'passed'),
        'sent_to_person': sum(1 for one in ends if one.get('waits')),
        'closed': sum(1 for one in ends
                      if one.get('state') == 'closed_unresolved'),
        'processes': sum(one.get('processes', 0) for one in ends),
        'cost_usd': round(sum(known), 4),
        'cost_missing': sum(one.get('cost_missing', 0) for one in ends),
        'seconds': sum(one.get('seconds', 0) for one in ends),
    }
    levels = {}
    for level in kinds.LEVELS:
        mine = [one for one in ends if one.get('level') == level]
        passed = [one for one in mine if one.get('state') == 'passed']
        looked = [one for one in passed if _looked_again(one, ends, window)]
        found_blocking = sum((one.get('found') or {}).get('Blocker', 0) +
                             (one.get('found') or {}).get('Major', 0)
                             for one in mine)
        fixed = sum(one.get('fixed', 0) for one in mine)
        cost = sum(one['cost_usd'] for one in mine
                   if isinstance(one.get('cost_usd'), (int, float)))
        answers = [worth.get((one.get('project'), one.get('id'),
                              one.get('cycle'))) for one in mine]
        levels[level] = {
            'reviews': len(mine),
            'level_by': {by: sum(1 for one in mine if one.get('level_by') ==
                                 by) for by in _SHOWN_BY},
            'over_picked_share': _share(sum(
                1 for one in mine if one.get('round1_blocking', 0) == 0),
                len(mine)),
            'missed': sum(1 for one in mine
                          if (one.get('project'), one.get('id'),
                              one.get('cycle')) in missed),
            'looked_again': len(looked),
            'never_looked_again': len(passed) - len(looked),
            'noisy_share': _share(sum(one.get('overruled', 0)
                                      for one in mine), found_blocking),
            'cost_per_review': _share(cost, len(mine)),
            'cost_per_fixed': _share(cost, fixed),
            'worth': {answer: answers.count(answer) for answer in
                      ('yes', 'too_much', 'too_little')},
        }
    noisy = [one['noisy_share'] for one in levels.values()
             if one['noisy_share'] is not None]
    learning = _learning(lines, ends)
    totals.update(learning['totals'])
    metrics = {'ask_passed_share': _share(passed_asks, asks),
               'ask_unanswered_share': _share(unanswered, asks),
               'after_ask_share': _share(totals['after_ask'], asks),
               'noisy_share.any': max(noisy) if noisy else None,
               **learning['metrics']}
    for level, one in levels.items():
        metrics[f'over_picked_share.{level}'] = one['over_picked_share']
        metrics[f'missed_count.{level}'] = one['missed'] if one[
            'reviews'] else None
        metrics[f'noisy_share.{level}'] = one['noisy_share']
    return {'totals': totals, 'levels': levels, 'metrics': metrics}


def _learning(lines, ends):
    """Returns the learn step's numbers (v0.3 spec part 7): of the reviews
    that fixed something, how many fixed their source, how many were never
    answered."""
    answers = {(one.get('project'), one.get('id'), one.get('cycle')):
               one.get('answer') for one in lines
               if one.get('event') == 'learned'}
    with_fixes = [(one.get('project'), one.get('id'), one.get('cycle'))
                  for one in ends if one.get('fixed', 0) > 0]
    got = [answers.get(key) for key in with_fixes]
    totals = {'with_fixes': len(with_fixes),
              'source_fixed': got.count('source'),
              'source_none': got.count('none'),
              'learn_unanswered': got.count(None)}
    return {'totals': totals, 'metrics': {
        'source_fixed_share': _share(totals['source_fixed'], len(got)),
        'learn_unanswered_share': _share(totals['learn_unanswered'],
                                         len(got))}}


def rules():
    """Returns defaults/report-rules.json's rules."""
    path = os.path.join(kinds.defaults_dir(), _RULES)
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def rule_line(rule, value):
    """Returns one rule's line: its number, and when it trips the mark and
    its then-text."""
    side = 'above' if 'above' in rule else 'below'
    limit = rule[side]
    if value is None:
        return f'* {rule["metric"]}: no data (rule: {side} {limit})'
    trips = value > limit if side == 'above' else value < limit
    line = f'* {rule["metric"]}: {value} (rule: {side} {limit})'
    return f'{line} {_TRIP} {rule["then"]}' if trips else line


def build(lines, days, window, today):
    """Returns the report's text."""
    numbers = measures(lines, window)
    totals = numbers['totals']
    out = [f'# fresheyes report, {today}', '',
           f'The last {days} days of the log.', '', '## Totals', '',
           f'* asks: {totals["asks"]}, passed: {totals["asks_passed"]} '
           f'(answered "Not a review:": {totals["asks_declined"]}, started '
           f'again with no answer: {totals["asks_unanswered"]})',
           f'* reviews: {totals["reviews"]}, of them after an ask: '
           f'{totals["after_ask"]}',
           f'* passed: {totals["passed"]}, sent to the person: '
           f'{totals["sent_to_person"]}, closed: {totals["closed"]}',
           f'* processes: {totals["processes"]}, cost: USD '
           f'{totals["cost_usd"]} ({totals["cost_missing"]} replies gave '
           f'no cost), time: {totals["seconds"]} s']
    out += ['', '## Learning from findings', '',
            f'* reviews that fixed something: {totals["with_fixes"]}; '
            f'source fixed: {totals["source_fixed"]}, no source: '
            f'{totals["source_none"]}, not answered: '
            f'{totals["learn_unanswered"]}']
    for level, one in numbers['levels'].items():
        by = ', '.join(f'{name} {count}' for name, count in
                       one['level_by'].items())
        worth = one['worth']
        out += ['', f'## {level}', '',
                f'* reviews: {one["reviews"]} (level set by: {by})',
                f'* over-picked share: {one["over_picked_share"]}',
                f'* missed: {one["missed"]} missed of {one["looked_again"]} '
                f'looked at again, {one["never_looked_again"]} never looked '
                f'at again; too_little answers: {worth["too_little"]}',
                f'* noisy share: {one["noisy_share"]}',
                f'* cost per review: {one["cost_per_review"]}, per blocking '
                f'finding fixed: {one["cost_per_fixed"]}',
                f'* worth: yes {worth["yes"]}, too_much {worth["too_much"]}, '
                f'too_little {worth["too_little"]}']
    out += ['', '## Rules', '']
    out.extend(rule_line(rule, numbers['metrics'].get(rule['metric']))
               for rule in rules())
    out += ['', _NOTE, '']
    return '\n'.join(out)


def write(settings, days=None):
    """Writes the report of the last days now; returns its path."""
    days = days or settings['report_every_days']
    today = datetime.date.today().isoformat()
    text = build(log.read(days), days, settings['missed_window_days'], today)
    path = os.path.join(reports_dir(), f'{today}.md')
    state.write_text(path, report_lib.mask(text,
                                           settings.get('secret_patterns')))
    return path


def newest():
    """Returns the newest report's date, or None."""
    folder = reports_dir()
    names = sorted(name for name in os.listdir(folder)
                   if name.endswith('.md')) if os.path.isdir(folder) else []
    for name in reversed(names):
        try:
            return datetime.date.fromisoformat(name[:-3])
        except ValueError:
            continue
    return None


def due(settings):
    """Returns whether a report is due: the newest is older than
    report_every_days (or there is none), and the log has lines since."""
    days = settings['report_every_days']
    last = newest()
    today = datetime.date.today()
    if last is not None and (today - last).days < days:
        return False
    lines = log.read(days)
    if last is None:
        return bool(lines)
    return any(log.stamp(one) and log.stamp(one).date() >= last
               for one in lines)


def run_if_due(settings):
    """Writes the report and one notice when one is due; returns its path or
    None."""
    if not due(settings):
        return None
    path = write(settings)
    notices.add(None, None, 'fresheyes weekly report ready', path,
                level='info')
    return path
