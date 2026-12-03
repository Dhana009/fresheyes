"""Notices for the person, read by the hub module (spec.md, On the hub).

The controller appends one line to ~/.claude/fresheyes/notices.jsonl for each
move into waiting_for_person and each pass with warnings, whichever path ran
review (the author's command or the automatic hook), and the SessionStart
hook one for each weekly report (level info); hooks/hub.ts sends each new
line to plugboard's hub (hubNotify, at its level) when a turn completes, or
as a toast without the hub.
"""

import secrets

from fresheyes import constants
from fresheyes import state


def add(project_root, target, title, body, level='warning'):
    """Appends one notice (level warning, or info for the weekly report)."""
    state.append_jsonl(state.user_file(constants.NOTICES_NAME), {
        'id': secrets.token_hex(8), 'time': state.now(), 'level': level,
        'project': project_root, 'target': target, 'title': title,
        'body': body})


def read():
    """Returns every notice, oldest first."""
    return state.read_jsonl(state.user_file(constants.NOTICES_NAME))
