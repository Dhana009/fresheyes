"""Stop hook (background, asyncRewake): the automatic review.

Run as: PYTHONPATH=<plugin root> python3 -m fresheyes.hook_review

Takes one queued target per stop (with auto_review 'ask', only one whose
cycle is open: the quick Stop hook asks about the others), unqueues it, runs
review once and exits 2, waking the writer with the output, when review
exits 1 or 3, passes with warnings, or fails with an error; else 0. So each
change, decision or ruling wakes the writer at most once. A review it starts runs each wave of processes
at once and starts a wave or a retry only when one more deadline_s fits in
the hook's 1000 s; a killed hook leaves an incomplete round (context.py).
The request is the person's own messages in the transcript the Stop hook's
input names (request.py).
"""

import os
import sys
import time

from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_input
from fresheyes import queue
from fresheyes import run as run_lib
from fresheyes import settings as settings_lib
from fresheyes import userconfig

WAKE_EXIT = 2


def budget(started, clock=time.monotonic):
    """Returns the hook's budget: whether one more deadline_s fits."""
    def fits(deadline_s):
        return clock() - started + deadline_s <= constants.HOOK_LIMIT_S
    return fits


def wake_text(out):
    """Returns the text that wakes the writer."""
    lines = [out['line']]
    if out.get('unmarked'):
        lines.append(f'Mark each finding: {userconfig.bin_command()} decide '
                     f'{out["target"]} <id> fix | contest --evidence "..."')
    if out.get('waiting_for'):
        lines.append('Tell the person in one line; they rule by typing '
                     f'"fresheyes rule {out["target"]} ...".')
    lines.append(f'Report: {out["report"]}')
    return '\n'.join(lines)


def handle(data, environ, clock=time.monotonic):
    """Reviews one queued target; returns (wake text or None)."""
    started = clock()
    project_root = hook_input.project_root(data, environ)
    mode = settings_lib.auto_review(settings_lib.load(project_root))
    if mode == 'off':
        return None
    waiting = [one for one in queue.targets(project_root)
               if mode == 'on' or queue.is_open(project_root, one)]
    if not waiting:
        return None
    target = waiting[0]
    queue.remove(project_root, target)
    try:
        out, code = controller.review(project_root, target, None,
                                      from_hook=True,
                                      budget=budget(started, clock),
                                      cwd=project_root,
                                      transcript=data.get('transcript_path'))
    except controller.ReviewError as error:
        return f'fresheyes: the automatic review of {target} failed: {error}'
    if code in (constants.EXIT_AUTHOR, constants.EXIT_PERSON) or (
            code == constants.EXIT_DONE and out.get('warnings')):
        return wake_text(out)
    return None


def main(raw, environ):
    """Runs the hook; returns (stderr text, exit code)."""
    if hook_input.inner(environ):
        return '', 0
    run_lib.stop_children_on_exit()
    try:
        text = handle(hook_input.read(raw), environ)
    except (OSError, ValueError) as error:
        return f'fresheyes: automatic review: {error}', 0
    return (text, WAKE_EXIT) if text else ('', 0)


if __name__ == '__main__':
    TEXT, CODE = main(sys.stdin.read(), os.environ)
    if TEXT:
        sys.stderr.write(TEXT + '\n')
    sys.exit(CODE)
