"""The request a work is judged against (spec.md, Card: their_words).

The file named by review --request, else the work's own request section (the
kind's request_from heading); read once when a cycle starts. With neither it
is {"source": "none"} and the intent items are reported not_judged.
"""

import re

from fresheyes import state

_HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')


def section(text, heading):
    """Returns the text under a markdown heading, or None.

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


def read(work_text, kind, request_file=None, request_name=None):
    """Returns their_words: {"source", "text"} or {"source": "none"}.

    Args:
        work_text: The work.
        kind: The work's kind.
        request_file: The absolute path given with --request, or None.
        request_name: How the request file is named in the card and report.

    Raises:
        ValueError: the request file cannot be read.
    """
    if request_file:
        text = state.read_text(request_file)
        if text is None:
            raise ValueError(f'unreadable request: {request_file}')
        return {'source': request_name or request_file, 'text': text}
    heading = kind.get('request_from')
    text = section(work_text, heading)
    if text:
        return {'source': f'the work\'s "{heading}" section', 'text': text}
    return {'source': 'none'}
