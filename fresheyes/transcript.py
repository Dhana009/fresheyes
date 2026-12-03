"""Reads the person's own messages from a Claude Code session transcript.

Adapted from truescribe 0.1.1's transcript.py (MIT, the same owner): the
transcript is a JSON Lines file, one entry per line. The person's own messages
are entries of type "user" whose content is text and whose origin is a human
(Claude Code 2.1.334 writes origin {"kind": "human"} and promptSource "typed").
Tool results, entries marked isMeta, isCompactSummary or isSidechain, local
command output and prompts a plugin sent (origin kind "plugin", promptSource
"system") are not the person speaking. fresheyes also leaves out its own
ruling and worth lines and messages of three words or fewer ("ok", "go on").

Which messages a review uses (spec.md, Card: their_words): the anchor is the
first tool call whose input names a work path; the window starts
request_before of the person's messages before it and runs to the end. A
missing or broken transcript reads as no messages: nothing here raises for a
bad file.
"""

import json

_USER = 'user'
_ASSISTANT = 'assistant'
_TEXT = 'text'
_TOOL_RESULT = 'tool_result'
_TOOL_USE = 'tool_use'
# Entries with any of these flags set are not the person speaking.
_NOT_THE_PERSON = ('isMeta', 'isCompactSummary', 'isSidechain')
# Text Claude Code writes as a user entry for a local command's output.
_LOCAL_OUTPUT_PREFIX = '<local-command-'
# fresheyes' own lines, which are rulings, not requests.
_OWN_LINES = ('fresheyes rule', 'fresheyes worth')
_SHORT_WORDS = 3


def _entries(path):
    """Yields each JSON object in the transcript; skips broken lines."""
    try:
        with open(path, encoding='utf-8', errors='replace') as handle:
            lines = handle.readlines()
    except (OSError, TypeError):
        return
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            yield entry


def _content(entry):
    """Returns the message content of an entry: a string, a list, or None."""
    message = entry.get('message')
    if not isinstance(message, dict):
        return None
    return message.get('content')


def _from_elsewhere(entry):
    """Returns whether a user entry was sent by something other than the
    person: a plugin or Claude Code itself."""
    origin = entry.get('origin')
    if isinstance(origin, dict) and origin.get('kind') not in (None, 'human'):
        return True
    return entry.get('promptSource') == 'system'


def person_text(entry):
    """Returns the text the person typed in an entry, or None.

    None for anything that is not a real message from the person, for
    fresheyes' own ruling and worth lines, and for a message of three words
    or fewer.
    """
    if entry.get('type') != _USER or _from_elsewhere(entry):
        return None
    if any(entry.get(flag) for flag in _NOT_THE_PERSON):
        return None
    content = _content(entry)
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        if any(isinstance(part, dict) and part.get('type') == _TOOL_RESULT
               for part in content):
            return None
        text = '\n'.join(part.get('text', '') for part in content
                         if isinstance(part, dict) and
                         part.get('type') == _TEXT and
                         isinstance(part.get('text'), str))
    else:
        return None
    text = text.strip()
    if not text or text.startswith(_LOCAL_OUTPUT_PREFIX):
        return None
    if text.lower().startswith(_OWN_LINES):
        return None
    if len(text.split()) <= _SHORT_WORDS:
        return None
    return text


def _names_work(entry, paths):
    """Returns whether an assistant entry holds a tool call whose input
    names one of the work's paths."""
    if entry.get('type') != _ASSISTANT:
        return False
    content = _content(entry)
    if not isinstance(content, list):
        return False
    for part in content:
        if isinstance(part, dict) and part.get('type') == _TOOL_USE:
            text = json.dumps(part.get('input'), ensure_ascii=False)
            if any(path in text for path in paths):
                return True
    return False


def window(path, paths, settings):
    """Returns the person's messages a review of these paths is judged
    against.

    Args:
        path: The transcript file, or None.
        paths: The work's project-relative paths.
        settings: The settings (request_before, request_messages,
            request_messages_no_anchor, request_chars).

    Returns:
        (messages oldest first, each cut at request_chars;
         {"anchored": bool, "messages": kept, "of": in the window}).
    """
    messages = []
    anchor = None
    for entry in _entries(path) if path else ():
        if anchor is None and _names_work(entry, paths):
            anchor = len(messages)
        text = person_text(entry)
        if text is not None:
            messages.append(text)
    if anchor is None:
        chosen = messages[-settings['request_messages_no_anchor']:] if (
            settings['request_messages_no_anchor'] > 0) else []
        seen = len(chosen)
    else:
        start = max(0, anchor - settings['request_before'])
        inside = messages[start:]
        seen = len(inside)
        most = settings['request_messages']
        before = anchor - start
        if len(inside) > most:
            newest = max(0, most - before)
            inside = inside[:before] + (inside[-newest:] if newest else [])
        chosen = inside
    cut = settings['request_chars']
    chosen = [text if len(text) <= cut else text[:cut] + ' [cut]'
              for text in chosen]
    return chosen, {'anchored': anchor is not None,
                    'messages': len(chosen), 'of': seen}
