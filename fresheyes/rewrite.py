"""Tells new work from a fix (spec.md, States: the rewrite row).

The work changed since the cycle last left it by anything but a fix: any
change but the fixer's write-back; with fixer author, a changed line more
than break_context_lines from every marked_fix finding of its file (a changed
file that is not text: one with no marked_fix finding); or more than
rewrite_share of the previous round's lines, over all the work's text files,
removed or replaced (v0.2 spec part 1: per file, the share over all).
"""

import difflib

from fresheyes import merge


def _gone(previous, current):
    """Returns (lines of previous removed or replaced, lines of previous)."""
    old = previous.splitlines()
    if not old:
        return 0, 0
    matcher = difflib.SequenceMatcher(a=old, b=current.splitlines(),
                                      autojunk=False)
    gone = sum(high - low for tag, low, high, _, _ in matcher.get_opcodes()
               if tag in ('replace', 'delete'))
    return gone, len(old)


def share_changed(previous, current):
    """Returns the share of previous's lines removed or replaced, over every
    text file of two copies (files.Work)."""
    gone = total = 0
    for path in previous.text_paths():
        one_gone, one_total = _gone(previous.texts[path],
                                    current.texts.get(path, ''))
        gone += one_gone
        total += one_total
    return gone / total if total else 0.0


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
    """Returns (file, line) of the changed lines of previous farther than
    context from every marked_fix finding of their file (the author's
    changes that are not fixes); (file, None) for a changed file that is not
    text and has no marked_fix finding."""
    far = []
    for path in previous.paths:
        if previous.file_hash(path) == current.file_hash(path):
            continue
        mine = [f for f in findings if f['status'] == 'marked_fix' and
                (f.get('location') or {}).get('file', path) == path]
        if path not in previous.texts or path not in current.texts:
            if not mine:
                far.append((path, None))
            continue
        work = merge.Work(previous.texts[path])
        anchors = [_finding_line(f, work) for f in mine]
        far.extend((path, line) for line in sorted(_old_lines_touched(
            previous.texts[path], current.texts[path]))
                   if all(abs(line - anchor) > context for anchor in anchors))
    return far


def new_work(cycle, findings, left_text, current, previous_round):
    """Returns why the change is new work, or None when it is not.

    Args:
        cycle: The cycle (its settings).
        findings: Its list.
        left_text: The work as the cycle last left it (files.Work).
        current: The work now (files.Work).
        previous_round: The previous round's copy (files.Work).
    """
    settings = cycle['settings']
    if current.hash() != left_text.hash():
        if settings['fixer'] != 'author':
            return 'the work changed, and not by the fixer'
        far = far_from_fixes(left_text, current, findings,
                             settings['break_context_lines'])
        if far:
            path, line = far[0]
            where = (f'line {line} of the previous copy of {path}'
                     if line is not None else f'{path}, not text')
            return ('the author changed lines far from every finding marked '
                    f'fix ({where})')
    share = share_changed(previous_round, current)
    if share > settings['rewrite_share']:
        return (f'{share:.0%} of the previous round\'s lines were removed or '
                'replaced')
    return None
