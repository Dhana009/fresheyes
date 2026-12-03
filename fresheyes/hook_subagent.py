"""PreToolUse hook (Agent, Task): asks once when a subagent's task sounds like
a review (v0.2 spec part 4).

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_subagent

The task is tool_input.description, a new line, and tool_input.prompt. When
it holds one of review_words (whole word or phrase, any case): a description
starting "Not a review:" (any case) is the agent's answer to the ask, let
through and logged "ask_declined"; else, when this task was not asked about
before in this session, the hook denies the start once with the ask
(defaults/ask.md, a question) as its reason, so the calling agent reads it,
and logs "ask"; the same task again, with no answer, is let through and
logged "ask_passed".
With ask_on_subagent "note" it lets the task start and logs "ask_noted";
with "off", or inside a fresheyes process, it does nothing. The log keeps a
hash of the task and the matched words, never the task. Any error lets the
task start and writes one line to errors.log.
"""

import hashlib
import json
import os
import re
import sys

from fresheyes import hook_input
from fresheyes import kinds
from fresheyes import log
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import userconfig

_ASKED = 'asked'
DECLINED = 'not a review:'


def matched_words(text, words):
    """Returns the review words in a text, whole word or phrase, any case."""
    found = []
    for word in words or []:
        pattern = r'(?<!\w)' + re.escape(word) + r'(?!\w)'
        if word and re.search(pattern, text, re.IGNORECASE):
            found.append(word)
    return found


def asked_file(project_root, session):
    """Returns .fresheyes/asked/<session>.txt (an odd session id hashed)."""
    name = str(session or 'none')
    if not re.match(r'^[A-Za-z0-9_-]{1,80}$', name):
        name = hashlib.sha256(name.encode()).hexdigest()[:32]
    return os.path.join(state.state_root(project_root), _ASKED,
                        f'{name}.txt')


def ask_text(words):
    """Returns the deny reason: defaults/ask.md with the matched words and
    bin/fresheyes's full path."""
    text = state.read_text(os.path.join(kinds.defaults_dir(), 'ask.md'))
    if text is None:
        raise ValueError('defaults/ask.md is missing')
    return text.replace('{words}', ', '.join(f'"{word}"' for word in words)) \
        .replace('{bin}', userconfig.bin_command()).strip()


def decide(data, environ):
    """Returns the hook's answer: a deny, or None to let the task start."""
    project_root = hook_input.project_root(data, environ)
    settings = settings_lib.load(project_root)
    mode = settings.get('ask_on_subagent', 'ask')
    if mode == 'off':
        return None
    given = data.get('tool_input') or {}
    text = f'{given.get("description") or ""}\n{given.get("prompt") or ""}'
    words = matched_words(text, settings.get('review_words'))
    if not words:
        return None
    key = hashlib.sha256(text.encode('utf-8')).hexdigest()
    session = data.get('session_id') or ''
    common = {'session': session, 'project': project_root, 'text_hash': key}
    if str(given.get('description') or '').strip().lower().startswith(
            DECLINED):
        log.append('ask_declined', words=words, **common)
        return None
    path = asked_file(project_root, session)
    seen = set((state.read_text(path) or '').split())
    if key in seen:
        log.append('ask_passed', **common)
        return None
    if mode != 'ask':
        log.append('ask_noted', words=words, **common)
        return None
    reason = ask_text(words)
    state.ensure_state_root(project_root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as out:
        out.write(key + '\n')
    log.append('ask', words=words, **common)
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                                   'permissionDecision': 'deny',
                                   'permissionDecisionReason': reason}}


def main(raw, environ):
    """Runs the hook; returns (stdout text, exit code), always exit 0."""
    if hook_input.inner(environ):
        return '', 0
    try:
        answer = decide(hook_input.read(raw), environ)
    except Exception as error:  # pylint: disable=broad-exception-caught
        log.error('hook_subagent', f'{type(error).__name__}: {error}')
        return '', 0
    return (json.dumps(answer) if answer else ''), 0


if __name__ == '__main__':
    TEXT, CODE = main(sys.stdin.read(), os.environ)
    sys.stdout.write(TEXT)
    sys.exit(CODE)
