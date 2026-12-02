"""Checks findings against the work and merges round 1 into one list (code).

spec.md, Merge: drop a finding whose item is not in the pass bar, whose quote
(runs of white space read as one space) is not in the work, or whose absence
fails its rule; merge duplicates (same item and one quote holds the other,
or for absences the same item and after_line) keeping the highest severity
and that finding's evidence, found_by counting the runs; an item fails when
any kept finding has it; findings at or above pass_blocking get ids
c<cycle>-r1-<perspective>-<n>, numbered by severity then line; the rest are
noted and never block.
"""

import re

from fresheyes import kinds

_SPACE = re.compile(r'\s+')


def normalise(text):
    """Returns text with each run of white space read as one space."""
    return _SPACE.sub(' ', text or '').strip()


class Work:
    """A work's text, with a way back from normalised text to its lines."""

    def __init__(self, text):
        self.text = text
        self.lines = text.splitlines()
        chars = []
        line_of = []
        line = 1
        last_space = True
        for char in text:
            if char.isspace():
                if not last_space:
                    chars.append(' ')
                    line_of.append(line)
                last_space = True
            else:
                chars.append(char)
                line_of.append(line)
                last_space = False
            if char == '\n':
                line += 1
        self.flat = ''.join(chars)
        self.line_of = line_of

    def quote_lines(self, quote):
        """Returns the first line of every place the quote appears."""
        wanted = normalise(quote)
        found = []
        if not wanted:
            return found
        start = self.flat.find(wanted)
        while start != -1:
            found.append(self.line_of[start])
            start = self.flat.find(wanted, start + 1)
        return found

    def has_near(self, words, after_line, context):
        """Returns whether any of words appears within context lines of
        after_line."""
        low = max(0, after_line - context - 1)
        high = min(len(self.lines), after_line + context)
        near = normalise('\n'.join(self.lines[low:high]))
        return any(normalise(word) and normalise(word) in near
                   for word in words)


def check(finding, item, work, items, context):
    """Checks one finding's evidence in code.

    Args:
        finding: A finding from an answer (severity, location, quote,
            absence, evidence).
        item: Its checklist item.
        work: The Work it is about.
        items: The pass bar's items.
        context: break_context_lines.

    Returns:
        (the finding with item set and its line fixed, None), or (None, why
        it was dropped).
    """
    if item not in items:
        return None, f'item {item} is not in the pass bar'
    kept = dict(finding, item=item)
    location = dict(finding.get('location') or {})
    quote = finding.get('quote')
    absence = finding.get('absence')
    if quote:
        lines = work.quote_lines(quote)
        if not lines:
            return None, 'its quote is not in the work'
        said = location.get('line') or 0
        location['line'] = min(lines, key=lambda line: abs(line - said))
    elif absence:
        words = [word for word in absence.get('words') or [] if word]
        after = absence.get('after_line')
        if not words:
            return None, 'its absence names no words'
        if not isinstance(after, int) or not 0 <= after <= len(work.lines):
            return None, 'its absence is placed outside the work'
        if work.has_near(words, after, context):
            return None, 'the words it says are missing are there'
        location['line'] = after
    else:
        return None, 'it has neither a quote nor an absence'
    kept['location'] = location
    return kept, None


def same(one, other):
    """Returns whether two checked findings are duplicates."""
    if one['item'] != other['item']:
        return False
    if one.get('quote') and other.get('quote'):
        left, right = normalise(one['quote']), normalise(other['quote'])
        return left in right or right in left
    if one.get('absence') and other.get('absence'):
        return one['absence'].get('after_line') == \
            other['absence'].get('after_line')
    return False


def _rank(finding):
    """Sort key: most severe first, then by line."""
    return (-kinds.SEVERITY_ORDER.index(finding['severity']),
            finding['location'].get('line', 0))


def keep_most_severe(findings, most):
    """Returns (the most severe findings, at most most, whether any were cut).
    """
    ordered = sorted(findings, key=_rank)
    return ordered[:most], len(ordered) > most


def round_one(runs, work, pass_bar, cycle, context, changed_lines=None):
    """Merges round 1's answers into the frozen list.

    Args:
        runs: [{"perspective", "run", "findings": [checked-or-not findings,
            each with "item"]}].
        work: The Work.
        pass_bar: {"blocking", "items", ...}.
        cycle: The cycle number.
        context: break_context_lines.
        changed_lines: After a pass, the set of changed line numbers; a
            finding elsewhere becomes a late find. None for a full cycle.

    Returns:
        {"list": findings, "verdicts": {item: verdict}, "dropped": [...],
         "late": [...]}.
    """
    merged = []
    dropped = []
    late = []
    for one_run in runs:
        label = f'{one_run["perspective"]}-{one_run["run"]}'
        for raw in one_run['findings']:
            finding, why = check(raw, raw.get('item'), work,
                                 pass_bar['items'], context)
            if finding is None:
                dropped.append({'run': label, 'item': raw.get('item'),
                                'why': why})
                continue
            if changed_lines is not None and not _on_changed(
                    finding, changed_lines):
                late.append(dict(finding, run=label))
                continue
            twin = next((kept for kept in merged if same(kept, finding)),
                        None)
            if twin is None:
                finding['found_by'] = {label}
                merged.append(finding)
                continue
            twin['found_by'].add(label)
            if (kinds.SEVERITY_ORDER.index(finding['severity']) >
                    kinds.SEVERITY_ORDER.index(twin['severity'])):
                for key in ('severity', 'evidence', 'quote', 'absence',
                            'location'):
                    twin[key] = finding.get(key)
    verdicts = {item: 'pass' for item in pass_bar['items']}
    for finding in merged:
        verdicts[finding['item']] = 'fail'
    return {'list': _number(merged, pass_bar['blocking'], cycle),
            'verdicts': verdicts, 'dropped': dropped, 'late': late}


def _on_changed(finding, changed_lines):
    """Returns whether a finding sits on a changed line."""
    line = finding['location'].get('line')
    if finding.get('absence'):
        return line in changed_lines or (line + 1) in changed_lines
    return line in changed_lines


def _number(findings, blocking, cycle):
    """Gives ids and statuses: blocking ones open, the rest noted."""
    out = []
    counts = {}
    for finding in sorted(findings, key=_rank):
        perspective = finding['item'].split('.', 1)[0]
        blocks = kinds.at_or_above(finding['severity'], blocking)
        key = (perspective, blocks)
        counts[key] = counts.get(key, 0) + 1
        number = counts[key]
        ident = (f'c{cycle}-r1-{perspective}-{number}' if blocks
                 else f'c{cycle}-r1-{perspective}-note-{number}')
        out.append({
            'id': ident, 'item': finding['item'],
            'severity': finding['severity'],
            'quote': finding.get('quote'), 'absence': finding.get('absence'),
            'location': finding['location'],
            'evidence': finding.get('evidence', ''),
            'found_by': len(finding['found_by']),
            'status': 'open' if blocks else 'noted',
            'failed_repairs': 0, 'round': 1,
        })
    return out
