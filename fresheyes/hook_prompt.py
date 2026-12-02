"""UserPromptSubmit hook: the person's rulings, and what waits for them.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_prompt

A guard against accidents (design.md, "Not locked"): a line the person types
that starts "fresheyes rule" is recorded as a ruling,
"fresheyes rule <target> <finding id or cycle> <ruling> [text]", and its
target is queued; a ruling that does not fit is refused with the reason. When
a target waits for the person, one line is added to the prompt's context:
"fresheyes: <target> waits for you (<reason>); <bin> status <target>", where
<bin> is bin/fresheyes's full path (the bare word is not on the PATH).
Also copies the hub's values. Never blocks: always exits 0.
"""

import json
import os
import shlex
import sys

from fresheyes import controller
from fresheyes import hook_input
from fresheyes import queue
from fresheyes import states
from fresheyes import store as store_lib
from fresheyes import userconfig

_PREFIX = ('fresheyes', 'rule')


def rulings(prompt):
    """Returns the ruling lines of a prompt, each as its words."""
    found = []
    for line in (prompt or '').splitlines():
        try:
            words = shlex.split(line.strip())
        except ValueError:
            continue
        if tuple(words[:2]) == _PREFIX:
            found.append(words[2:])
    return found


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
                         f'{userconfig.bin_command()} status {target}')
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
