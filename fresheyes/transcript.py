"""Reads the person's own messages from a Claude Code session transcript.

Adapted from truescribe 0.1.1's transcript.py (MIT, the same owner): the
transcript is a JSON Lines file, one entry per line. The person's own messages
are entries of type "user" whose content is text and whose origin is a human
(Claude Code 2.1.334 writes origin {"kind": "human"}); only those count, so an
entry with another origin (plugin, peer, task-notification) or none is never
the person. Tool results, entries marked isMeta, isCompactSummary or
isSidechain, local command output and text Claude Code wraps in tags are left
out too. fresheyes also leaves out its own
ruling and worth lines and messages of three words or fewer ("ok", "go on").

Which messages a review uses (spec.md, Card: their_words): the anchor is the
first tool call whose input names a work path; the window starts
request_before of the person's messages before it and runs to the end. A
missing or broken transcript reads as no messages: nothing here raises for a
bad file.
"""

import json

_USER = 'user'
_ATTACHMENT = 'attachment'
_QUEUED = 'queued_command'
_ASSISTANT = 'assistant'
_TEXT = 'text'
_TOOL_RESULT = 'tool_result'
_TOOL_USE = 'tool_use'
# Entries with any of these flags set are not the person speaking.
_NOT_THE_PERSON = ('isMeta', 'isCompactSummary', 'isSidechain')
# Text Claude Code writes as a user entry for a local command's output.
_LOCAL_OUTPUT_PREFIX = '<local-command-'
# Text Claude Code wraps in a user entry that the person did not type; older
# transcripts carry no origin, so the text itself is screened.
_WRAPPED_PREFIXES = ('<command-name>', '<command-message>',
                     '<command-args>', '<system-reminder>',
                     '<task-notification>', '[request interrupted by user')
# fresheyes' own lines, which are rulings, not requests.
_OWN_LINES = ('fresheyes rule', 'fresheyes worth')


def _entries(path):
    """Yields each JSON object in the transcript; skips broken lines."""
    try:
        with open(path, encoding='utf-8', errors='replace') as handle:
            for line in handle:
                try:
                    entry = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if isinstance(entry, dict):
                    yield entry
    except (OSError, TypeError, MemoryError):
        return


def _content(entry):
    """Returns the message content of an entry: a string, a list, or None."""
    message = entry.get('message')
    if not isinstance(message, dict):
        return None
    return message.get('content')


def _typed_by_person(entry):
    """Returns whether Claude Code marks a user entry as the person's own:
    origin {"kind": "human"}. Everything else, a plugin, another session, a
    task notice, or an entry with no origin at all (the summary a compacted
    chat starts with, "[Request interrupted by user]"), is not the person;
    a check that names what to leave out would miss the next new kind."""
    origin = entry.get('origin')
    return (isinstance(origin, dict) and origin.get('kind') == 'human' and
            entry.get('promptSource') != 'system')


def _queued(entry):
    """Returns the attachment of a message the person sent while the agent
    was working (Claude Code writes it as an "attachment" entry of type
    "queued_command" with origin human and commandMode "prompt"), or None."""
    attachment = entry.get('attachment')
    if entry.get('type') != _ATTACHMENT or not isinstance(attachment, dict):
        return None
    if attachment.get('type') != _QUEUED or attachment.get(
            'commandMode') != 'prompt' or attachment.get('isMeta'):
        return None
    return attachment if _typed_by_person(attachment) else None


def person_text(entry, short_words):
    """Returns the text the person typed in an entry, or None.

    None for anything that is not a real message from the person, for
    fresheyes' own ruling and worth lines, and for a message of short_words
    words or fewer. A message sent while the agent was working counts too.
    """
    queued = _queued(entry)
    if queued is not None:
        content = queued.get('prompt')
    elif entry.get('type') != _USER or not _typed_by_person(entry):
        return None
    elif any(entry.get(flag) for flag in _NOT_THE_PERSON):
        return None
    else:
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
    if text.lower().startswith(_WRAPPED_PREFIXES):
        return None
    if text.lower().startswith(_OWN_LINES):
        return None
    if len(text.split()) <= short_words:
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
            request_messages_no_anchor, request_chars, request_short_words).

    Returns:
        (messages oldest first, each cut at request_chars;
         {"anchored": bool, "messages": kept, "of": in the window}).
    """
    messages = []
    anchor = None
    for entry in _entries(path) if path else ():
        if anchor is None and _names_work(entry, paths):
            anchor = len(messages)
        text = person_text(entry, settings['request_short_words'])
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
