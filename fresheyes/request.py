"""The request a work is judged against (spec.md, Card: their_words).

In order: the person's own messages in the caller's session (transcript.py:
the window by the work, request_before and request_messages), else the file
named by --request (for runs with no chat), else {"source": "none"} and the
request items are reported not_judged. The author's --ask text and the work's
own request section are never the request: the work's section stays part of
the work, and --ask is shown in the report beside the person's words (v0.4
plan, "The problem"). Read once when a cycle starts.
"""

import re

from fresheyes import state
from fresheyes import transcript as transcript_lib

CHAT = 'your messages in this chat'
# Between two of the person's messages in their_words' text.
SEPARATOR = '\n\n* * *\n\n'
_HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')


def section(text, heading):
    """Returns the text under a markdown heading, or None (the kind's
    assumptions_from section, cause.py).

    The section runs to the next heading of the same or a higher level; the
    heading's words are compared without case.
    """
    if not heading:
        return None
    lines = text.splitlines()
    for index, line in enumerate(lines):
        found = _HEADING.match(line)
        if found and found.group(2).strip().lower() == heading.lower():
            level = len(found.group(1))
            body = []
            for later in lines[index + 1:]:
                other = _HEADING.match(later)
                if other and len(other.group(1)) <= level:
                    break
                body.append(later)
            return '\n'.join(body).strip() or None
    return None


def read(work, settings, request_file=None, request_name=None,
         transcript=None):
    """Returns their_words: {"source", "text"[, "window"]} or
    {"source": "none"}.

    Args:
        work: The work (files.Work).
        settings: The settings (the request_* keys).
        request_file: The absolute path given with --request, or None.
        request_name: How the request file is named in the card and report.
        transcript: The caller's session transcript, or None.

    Raises:
        ValueError: the request file cannot be read.
    """
    messages, seen = transcript_lib.window(transcript, list(work.paths),
                                           settings)
    if messages:
        return {'source': CHAT, 'text': SEPARATOR.join(messages),
                'window': seen}
    if request_file:
        text = state.read_text(request_file)
        if text is None:
            raise ValueError(f'unreadable request: {request_file}')
        return {'source': request_name or request_file, 'text': text}
    return {'source': 'none'}
