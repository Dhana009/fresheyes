"""Tells new work from a fix (spec.md, States: the rewrite row).

The target changed since the cycle last left it by anything but a fix: any
change but the fixer's write-back; with fixer author, a changed line more
than break_context_lines from every marked_fix finding; or more than
rewrite_share of the previous round's copy removed or replaced.
"""

import difflib

from fresheyes import merge


def share_changed(previous, current):
    """Returns the share of previous's lines removed or replaced."""
    old = previous.splitlines()
    if not old:
        return 0.0
    matcher = difflib.SequenceMatcher(a=old, b=current.splitlines(),
                                      autojunk=False)
    gone = sum(high - low for tag, low, high, _, _ in matcher.get_opcodes()
               if tag in ('replace', 'delete'))
    return gone / len(old)


def _old_lines_touched(previous, current):
    """Returns the lines of previous a change touched (an insertion touches
    the line it follows)."""
    matcher = difflib.SequenceMatcher(a=previous.splitlines(),
                                      b=current.splitlines(), autojunk=False)
    touched = set()
    for tag, low, high, _, _ in matcher.get_opcodes():
        if tag in ('replace', 'delete'):
            touched.update(range(low + 1, high + 1))
        elif tag == 'insert':
            touched.add(max(1, low))
    return touched


def _finding_line(finding, work):
    """Returns a finding's line in a text: where its quote is, else its
    stored line."""
    if finding.get('quote'):
        lines = work.quote_lines(finding['quote'])
        if lines:
            said = (finding.get('location') or {}).get('line') or 0
            return min(lines, key=lambda line: abs(line - said))
    return (finding.get('location') or {}).get('line') or 0


def far_from_fixes(previous, current, findings, context):
    """Returns the changed lines of previous farther than context from
    every marked_fix finding (the author's changes that are not fixes)."""
    work = merge.Work(previous)
    anchors = [_finding_line(f, work) for f in findings
               if f['status'] == 'marked_fix']
    return sorted(line for line in _old_lines_touched(previous, current)
                  if all(abs(line - anchor) > context for anchor in anchors))


def new_work(cycle, findings, left_text, current, previous_round):
    """Returns why the change is new work, or None when it is not.

    Args:
        cycle: The cycle (its settings).
        findings: Its list.
        left_text: The target as the cycle last left it.
        current: The target now.
        previous_round: The previous round's copy.
    """
    settings = cycle['settings']
    if current != left_text:
        if settings['fixer'] != 'author':
            return 'the target changed, and not by the fixer'
        far = far_from_fixes(left_text, current, findings,
                             settings['break_context_lines'])
        if far:
            return ('the author changed lines far from every finding marked '
                    f'fix (line {far[0]} of the previous copy)')
    share = share_changed(previous_round, current)
    if share > settings['rewrite_share']:
        return (f'{share:.0%} of the previous round\'s lines were removed or '
                'replaced')
    return None
