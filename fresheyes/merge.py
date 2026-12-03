"""Checks findings against the work and merges round 1 into one list (code).

spec.md, Merge: drop a finding whose item is not in the pass bar, whose file
is not one of the work's paths (v0.2 spec part 1: an invented location),
whose quote (runs of white space read as one space) is not in the work, or
whose absence fails its rule, or, for an item that must quote the
person, whose asked_quote is not in their words (v0.4); merge duplicates
(same item and one quote holds the other, or for absences the same item and
after_line) keeping the highest severity
and that finding's evidence, found_by counting the runs; an item fails when
any kept finding has it; findings at or above pass_blocking get ids
c<cycle>-r1-<perspective>-<n>, numbered by severity then line; the rest are
noted and never block. A finding on a file that is not text has no line and
no quote or absence to check; its evidence names what was seen.
"""

import posixpath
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


class Where:
    """A review's files, for checking findings: a Work per text file, and
    the paths of the other files."""

    def __init__(self, work):
        """Args: work: a files.Work."""
        self.texts = {path: Work(work.texts[path])
                      for path in work.text_paths()}
        self.binary = set(work.binary)
        self.paths = list(work.paths)


def file_of(finding, paths):
    """Returns the work path a finding's location names, or None."""
    name = (finding.get('location') or {}).get('file')
    if not isinstance(name, str) or not name.strip():
        return None
    name = name.strip()
    while name.startswith('./'):
        name = name[2:]
    normal = posixpath.normpath(name)
    return normal if normal in paths else None


def asked(cycle):
    """Returns the request rule of a cycle for check(): (the items that must
    quote the person, their words normalised), or None."""
    quoting = set(cycle.get('quoting') or [])
    text = (cycle.get('their_words') or {}).get('text')
    if not quoting or not text:
        return None
    return quoting, normalise(text)


_ELLIPSIS = re.compile('\\.\\.\\.|\N{HORIZONTAL ELLIPSIS}')
_QUOTE_MARKS = ('\'"\N{LEFT DOUBLE QUOTATION MARK}'
                '\N{RIGHT DOUBLE QUOTATION MARK}'
                '\N{LEFT SINGLE QUOTATION MARK}'
                '\N{RIGHT SINGLE QUOTATION MARK} ')


def _in_their_words(quote, words):
    """Returns whether a quote is in their words: each part between two
    ellipses, without the quote marks around it, white space read as one."""
    parts = [normalise(part).strip(_QUOTE_MARKS)
             for part in _ELLIPSIS.split(quote or '')]
    parts = [part for part in parts if part]
    return bool(parts) and all(part in words for part in parts)


def check(finding, item, where, items, context, request=None):
    """Checks one finding's evidence in code.

    Args:
        finding: A finding from an answer (severity, location, quote,
            absence, evidence, asked_quote).
        item: Its checklist item.
        where: The Where it is about.
        items: The pass bar's items it may name.
        context: break_context_lines.
        request: asked(cycle): the items that must quote the person and
            their words, or None.

    Returns:
        (the finding with item set and its file and line fixed, None), or
        (None, why it was dropped).
    """
    if item not in items:
        return None, f'item {item} is not in the pass bar'
    if request is not None and item in request[0]:
        if not (finding.get('asked_quote') or '').strip():
            return None, 'it quotes none of their words (asked_quote)'
        if not _in_their_words(finding['asked_quote'], request[1]):
            return None, 'its asked_quote is not in their words'
    path = file_of(finding, where.paths)
    if path is None:
        named = (finding.get('location') or {}).get('file')
        return None, f'its file {named!r} is not in the work'
    kept = dict(finding, item=item)
    location = dict(finding.get('location') or {}, file=path)
    if path in where.binary:
        if not (finding.get('evidence') or '').strip():
            return None, 'it names nothing seen in the file'
        location['line'] = None
        kept.update(quote=None, absence=None, location=location)
        return kept, None
    work = where.texts[path]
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
    if one['location'].get('file') != other['location'].get('file'):
        return False
    if one['location'].get('line') is None:
        # A finding on a file that is not text has no quote to compare: it
        # repeats another only when both say the same (case and white space
        # ignored).
        return (other['location'].get('line') is None and
                normalise(one.get('evidence')).lower() ==
                normalise(other.get('evidence')).lower())
    if one.get('quote') and other.get('quote'):
        left, right = normalise(one['quote']), normalise(other['quote'])
        return left in right or right in left
    if one.get('absence') and other.get('absence'):
        return one['absence'].get('after_line') == \
            other['absence'].get('after_line')
    return False


def _rank(finding):
    """Sort key: most severe first, then by line."""
    location = finding['location']
    return (-kinds.SEVERITY_ORDER.index(finding['severity']),
            location.get('file') or '', location.get('line') or 0)


def keep_most_severe(findings, most):
    """Returns (the most severe findings, at most most, whether any were cut).
    """
    ordered = sorted(findings, key=_rank)
    return ordered[:most], len(ordered) > most


def round_one(runs, where, pass_bar, cycle, context, changed_lines=None,
              items=None, request=None):
    """Merges round 1's answers into the frozen list.

    Args:
        runs: [{"perspective", "run", "findings": [checked-or-not findings,
            each with "item"]}].
        where: The Where.
        pass_bar: {"blocking", "items", ...}.
        cycle: The cycle number.
        context: break_context_lines.
        changed_lines: After a pass, {path: changed line numbers} of the
            files that changed ([] for a changed file that is not text); a
            finding elsewhere becomes a late find. None for a full cycle.
        items: The items a finding may name (the pass bar's, less those not
            judged), or None for the pass bar's.
        request: asked(cycle), or None.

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
            finding, why = check(raw, raw.get('item'), where,
                                 pass_bar['items'] if items is None
                                 else items, context, request)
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
                            'location', 'asked_quote'):
                    twin[key] = finding.get(key)
    verdicts = {item: 'pass' for item in pass_bar['items']}
    for finding in merged:
        verdicts[finding['item']] = 'fail'
    return {'list': _number(merged, pass_bar['blocking'], cycle),
            'verdicts': verdicts, 'dropped': dropped, 'late': late}


def _on_changed(finding, changed_lines):
    """Returns whether a finding sits on a changed line (any finding on a
    changed file that is not text)."""
    path = finding['location'].get('file')
    if path not in changed_lines:
        return False
    line = finding['location'].get('line')
    if line is None:
        return True
    lines = set(changed_lines[path])
    if finding.get('absence'):
        return line in lines or (line + 1) in lines
    return line in lines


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
            'asked_quote': finding.get('asked_quote'),
            'location': finding['location'],
            'evidence': finding.get('evidence', ''),
            'found_by': len(finding['found_by']),
            'status': 'open' if blocks else 'noted',
            'failed_repairs': 0, 'round': 1,
        })
    return out
