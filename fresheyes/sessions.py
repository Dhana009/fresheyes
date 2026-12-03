"""Where each session's transcript is (spec.md, Files: sessions/).

The UserPromptSubmit hook records the transcript_path Claude Code gives it,
by session, in ~/.claude/fresheyes/sessions/<sha256 of the session id>.json;
fresheyes review, run from that session's Bash, finds it by
CLAUDE_CODE_SESSION_ID. It lives in the user's folder, not the project's,
because a session may review work in another project folder. Only the
caller's own session is ever read, so other chats never mix in.
"""

import hashlib
import os

from fresheyes import state

_FOLDER = 'sessions'


def _file(session_id):
    """Returns the record file of a session."""
    key = hashlib.sha256(str(session_id).encode()).hexdigest()
    return os.path.join(state.user_dir(), _FOLDER, key + '.json')


def record(session_id, transcript_path):
    """Records a session's transcript path; does nothing without both."""
    if not session_id or not transcript_path:
        return
    path = _file(session_id)
    if state.read_json(path, {}).get('transcript_path') == transcript_path:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    state.write_json(path, {'transcript_path': transcript_path})


def transcript(session_id):
    """Returns a session's transcript path, or None."""
    if not session_id:
        return None
    value = state.read_json(_file(session_id), {}).get('transcript_path')
    return value if isinstance(value, str) and value else None
