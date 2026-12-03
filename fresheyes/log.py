"""The measurements log and the errors log (v0.2 spec part 5).

~/.claude/fresheyes/log-<YYYY-MM>.jsonl, append-only, one line per event
("ask", "ask_passed", "ask_noted", "cycle_end", "worth"), each with its time
("at"). Code writes it, never a model; it holds paths, numbers and the
agent's --why words, never file contents. A hook that fails writes one line
to ~/.claude/fresheyes/errors.log and never blocks the agent's work.
"""

import datetime
import os

from fresheyes import state

ERRORS = 'errors.log'


def _now():
    """Returns the current time in UTC."""
    return datetime.datetime.now(datetime.timezone.utc)


def path(when=None):
    """Returns the log file of a month (this month by default)."""
    when = when or _now()
    return state.user_file(f'log-{when:%Y-%m}.jsonl')


def append(event, **fields):
    """Appends one event line; returns it."""
    entry = dict({'at': _now().strftime('%Y-%m-%dT%H:%M:%SZ'),
                  'event': event}, **fields)
    state.append_jsonl(path(), entry)
    return entry


def stamp(entry):
    """Returns an entry's time, or None when it has none."""
    try:
        return datetime.datetime.strptime(
            entry.get('at', ''), '%Y-%m-%dT%H:%M:%SZ').replace(
                tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


def read(days):
    """Returns the lines of the last days, oldest first (this month's file
    and as many earlier ones as the days reach)."""
    now = _now()
    since = now - datetime.timedelta(days=days)
    months = []
    month = datetime.datetime(since.year, since.month, 1,
                              tzinfo=datetime.timezone.utc)
    while month <= now:
        months.append(month)
        month = (month + datetime.timedelta(days=32)).replace(day=1)
    found = []
    for one in months:
        for entry in state.read_jsonl(path(one)):
            when = stamp(entry)
            if when is not None and when >= since:
                found.append(entry)
    return found


def asked_recently(project_root, session, minutes=30):
    """Returns whether an ask was logged in the last minutes: in this
    session when it is known, else in this project."""
    since = _now() - datetime.timedelta(minutes=minutes)
    for entry in read(1):
        if entry.get('event') != 'ask' or (stamp(entry) or since) < since:
            continue
        if session and entry.get('session') == session:
            return True
        if not session and entry.get('project') == project_root:
            return True
    return False


def error(where, what):
    """Writes one line to errors.log; never raises."""
    try:
        line = f'{_now():%Y-%m-%dT%H:%M:%SZ} {where}: {what}'.replace(
            '\n', ' ')
        os.makedirs(state.user_dir(), exist_ok=True)
        with open(state.user_file(ERRORS), 'a', encoding='utf-8') as out:
            out.write(line + '\n')
    except OSError:
        pass
