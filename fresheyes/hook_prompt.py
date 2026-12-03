"""UserPromptSubmit hook: the person's rulings, and what waits for them.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_prompt

A guard against accidents (design.md, "Not locked"): a line the person types
that starts "fresheyes worth" is logged as a worth answer,
"fresheyes worth <id> yes|too_much|too_little" (v0.2 spec part 5; Bash and
files never count); a line that starts "fresheyes rule" is recorded as a
ruling,
"fresheyes rule <target> <finding id or cycle> <ruling> [text]", and its
target is queued; a ruling that does not fit is refused with the reason. When
a target waits for the person, one line is added to the prompt's context:
"fresheyes: <target> waits for you (<reason>); <bin> status <target>; worth
it? type fresheyes worth <target> yes|too_much|too_little", where <bin> is
bin/fresheyes's full path (the bare word is not on the PATH).
Also copies the hub's values and records the session's transcript path
(sessions.py), so a review run from this session reads the person's own
messages. Never blocks: always exits 0.
"""

import json
import os
import shlex
import sys

from fresheyes import controller
from fresheyes import hook_input
from fresheyes import log
from fresheyes import queue
from fresheyes import review_id
from fresheyes import sessions
from fresheyes import states
from fresheyes import store as store_lib
from fresheyes import userconfig

_PREFIX = ('fresheyes', 'rule')
_WORTH = ('fresheyes', 'worth')
WORTH_ANSWERS = ('yes', 'too_much', 'too_little')


def lines_of(prompt, prefix):
    """Returns the lines of a prompt that start with a prefix, each as its
    words after the prefix."""
    found = []
    for line in (prompt or '').splitlines():
        try:
            words = shlex.split(line.strip())
        except ValueError:
            continue
        if tuple(words[:2]) == prefix:
            found.append(words[2:])
    return found


def rulings(prompt):
    """Returns the ruling lines of a prompt, each as its words."""
    return lines_of(prompt, _PREFIX)


def worth(project_root, words):
    """Logs one worth answer typed by the person; returns the context line.
    """
    if len(words) != 2 or words[1] not in WORTH_ANSWERS:
        return ('fresheyes: a worth answer is "fresheyes worth <id> '
                'yes|too_much|too_little"')
    try:
        ident = review_id.resolve(project_root, words[0], project_root)
    except ValueError as error:
        return f'fresheyes: worth refused: {error}'
    cycle = store_lib.Store(project_root, ident).latest()
    if cycle is None:
        return f'fresheyes: worth refused: {ident} has no review'
    log.append('worth', project=project_root, id=ident,
               cycle=cycle['cycle'], answer=words[1])
    return f'fresheyes: worth recorded: {words[1]} for {ident}'


def apply(project_root, words, session):
    """Records one ruling; returns the line for the context."""
    if len(words) < 3:
        return ('fresheyes: a ruling is "fresheyes rule <target> <finding id '
                'or cycle> <ruling> [text]"')
    target, on, ruling = words[:3]
    text = ' '.join(words[3:]) or None
    try:
        out, _ = controller.rule(project_root, target, on, ruling, text,
                                 session)
    except controller.ReviewError as error:
        return f'fresheyes: ruling refused: {error}'
    queue.add(project_root, out['target'], 'ruling')
    return (f'fresheyes: ruling recorded: {ruling} on {on} of '
            f'{out["target"]}; the cycle is now {out["state"]}')


def worth_question(ident):
    """Returns the one line that asks whether a review was worth it."""
    return (f'worth it? type fresheyes worth {ident} '
            'yes|too_much|too_little')


def waiting_lines(project_root):
    """Returns one line per target that waits for the person."""
    lines = []
    for target in queue.all_targets(project_root):
        cycle = controller.check_timeout(
            store_lib.Store(project_root, target),
            store_lib.Store(project_root, target).latest())
        if cycle and cycle['state'] == states.WAITING:
            lines.append(f'fresheyes: {target} waits for you '
                         f'({cycle["waiting_reason"]}); '
                         f'{userconfig.bin_command()} status {target}; '
                         f'{worth_question(target)}')
    return lines


def main(raw, environ):
    """Runs the hook; returns (stdout text, exit code)."""
    if hook_input.inner(environ):
        return '', 0
    hook_input.refresh_hub(environ)
    data = hook_input.read(raw)
    project_root = hook_input.project_root(data, environ)
    lines = []
    try:
        sessions.record(data.get('session_id'), data.get('transcript_path'))
        for words in lines_of(data.get('prompt'), _WORTH):
            lines.append(worth(project_root, words))
        for words in rulings(data.get('prompt')):
            lines.append(apply(project_root, words, data.get('session_id')))
        lines.extend(waiting_lines(project_root))
    except (OSError, ValueError) as error:
        lines.append(f'fresheyes: prompt hook: {error}')
    if not lines:
        return '', 0
    return json.dumps({'hookSpecificOutput': {
        'hookEventName': 'UserPromptSubmit',
        'additionalContext': '\n'.join(lines)}}), 0


if __name__ == '__main__':
    TEXT, CODE = main(sys.stdin.read(), os.environ)
    sys.stdout.write(TEXT)
    sys.exit(CODE)
