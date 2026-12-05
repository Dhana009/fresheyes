"""Writes the report and the chat line (spec.md, Formats and Command output).

The report starts with any warnings, then the request the work was judged
against (their words), then the state, the open findings, the changes, the
cause proposals, the noted findings and the late finds. The report and the
chat line mask every secret_patterns match.
"""

import re

from fresheyes import userconfig

_MASK = '[masked]'
_ENDED = ('passed', 'closed_unresolved', 'rewritten')


def mask(text, patterns):
    """Returns text with every match of the patterns replaced."""
    for pattern in patterns or []:
        try:
            text = re.sub(pattern, _MASK, text)
        except re.error:
            continue
    return text


def _where(finding):
    """Returns '<file> line N' for a finding ('no line' on a file that is
    not text)."""
    location = finding.get('location') or {}
    line = location.get('line')
    where = f'line {line}' if line is not None else 'no line'
    return f'{location["file"]} {where}' if location.get('file') else where


def _finding_line(finding):
    """Returns one report line for a finding."""
    if finding.get('quote'):
        said = f'"{finding["quote"]}"'
    else:
        absence = finding.get('absence') or {}
        said = f'missing: {absence.get("what", "")}'
    if finding.get('asked_quote'):
        said += f' (your words: "{finding["asked_quote"]}")'
    extra = [f'status {finding["status"]}']
    if finding.get('found_by'):
        extra.append(f'found by {finding["found_by"]}')
    if finding.get('failed_repairs'):
        extra.append(f'failed repairs {finding["failed_repairs"]}')
    return (f'* `{finding.get("id", "")}` {finding["severity"]} '
            f'{finding["item"]}, {_where(finding)}: {said}. '
            f'{finding.get("evidence", "")} ({", ".join(extra)})')


def _window_note(words):
    """Returns how many of the person's messages their_words holds, and
    where the window started."""
    seen = words.get('window')
    if not seen:
        return ''
    start = ('from a few before the work was first touched'
             if seen.get('anchored') else 'the newest; the work was not '
             'touched in this chat')
    return (f' ({seen.get("messages")} of {seen.get("of")} messages, '
            f'{start})')


def _causes(record, blocking):
    """Returns the report lines of the causes (the v0.5 pilot): each cause
    with its grade and tries, its findings under it."""
    out = ['## Causes, and the findings that block under each', '']
    if record.get('source') != 'synthesizer':
        out += [f'One cause per finding: {record.get("note")}.', '']
    by_id = {f['id']: f for f in blocking}
    grouped = set()
    for number, cause in enumerate(record.get('causes') or [], 1):
        mine = [by_id[i] for i in cause['findings'] if i in by_id]
        grouped.update(cause['findings'])
        if not mine:
            continue
        out.append(f'### Cause {number} ({cause["grade"]}): {cause["cause"]}'
                   f' `{cause["id"]}`')
        out.append('')
        for one in cause.get('tries') or []:
            out.append(f'Round {one.get("round")}: ' + (
                'fix kept' if one.get('kept') else
                f'fix not kept: {one.get("why")}'))
        if cause.get('tries'):
            out.append('')
        out.extend(_finding_line(f) for f in mine)
        out.append('')
    rest = [f for f in blocking if f['id'] not in grouped]
    if rest:
        out += ['### In no cause', '']
        out.extend(_finding_line(f) for f in rest)
        out.append('')
    if not blocking:
        out += ['None.', '']
    return out[:-1] if out and out[-1] == '' else out


def build(target, cycle, findings, extra, settings):
    """Returns the report's text, masked.

    Args:
        target: The work's project-relative path.
        cycle: The cycle (state, round, their_words, verdicts...).
        findings: The list.
        extra: {"warnings", "late", "notes", "proposals", "changes",
            "dropped", "waiting_for", "learn"}: lists of lines or dicts,
            and the learn step's text or None.
        settings: The cycle's settings (secret_patterns).
    """
    out = [f'# fresheyes: {target}', '']
    for warning in extra.get('warnings', []):
        out.append(f'**Warning:** {warning}')
    if extra.get('warnings'):
        out.append('')
    words = cycle['their_words']
    out.append('## The request (their words)')
    out.append('')
    if words.get('source') == 'none':
        out.append('No request from the person: no messages of theirs in '
                   'this chat and no --request file. The intent items are '
                   'not judged.')
    else:
        out.append(f'From {words["source"]}{_window_note(words)}:')
        out.append('')
        out.extend(('> ' + line).rstrip()
                   for line in words.get('text', '').splitlines())
    if cycle.get('author_ask'):
        out += ['', "The author's summary (--ask; shown, never judged "
                    'against):', '', '> ' + cycle['author_ask']]
    out += ['', f'## State: {cycle["state"]} (cycle {cycle["cycle"]}, '
                f'round {cycle["round"]})', '']
    if cycle.get('level'):
        out += [f'Level {cycle["level"]} (set by {cycle.get("level_by")}); '
                f'files: {", ".join(cycle.get("paths") or [target])}', '']
    money = extra.get('money')
    if money:
        out.append(f'Money: USD {money["spent"]:.2f} spent of a limit of USD '
                   f'{money["limit"]:.2f} (money_limit_usd).')
        if money['by_step']:
            out.append('By step: ' + ', '.join(
                f'{step} USD {usd:.2f}' for step, usd in
                sorted(money['by_step'].items())) + '.')
        out.append('')
    if extra.get('waiting_for') == 'money_limit':
        out.append('Waiting for the person: money_limit. Everything done so '
                   'far is kept; raise money_limit_usd for this level and '
                   f'run review {target} again to go on from here, or close '
                   'the review.')
        out.append('')
    elif extra.get('waiting_for'):
        out.append(f'Waiting for the person: {extra["waiting_for"]}. '
                   'Step back and reconsider the approach; rule by typing '
                   f'"fresheyes rule {target} <finding or cycle> <ruling>".')
        out.append('')
    blocking = [f for f in findings if f['status'] != 'noted']
    if extra.get('causes'):
        out.extend(_causes(extra['causes'], blocking))
    else:
        out.append('## Findings that block')
        out.append('')
        if blocking:
            out.extend(_finding_line(f) for f in blocking)
        else:
            out.append('None.')
    for title, key in (('New work, not reviewed (never blocks)',
                        'new_work'),
                       ('File changed while a fix ran', 'file_changed'),
                       ('Changes', 'changes'), ('Cause proposals',
                                                'proposals'),
                       ('Notes', 'notes'),
                       ('Settings ignored (a plugin or the project may only '
                        'add to a review)', 'ignored')):
        lines = extra.get(key) or []
        if lines:
            out += ['', f'## {title}', '']
            out.extend(f'* {line}' for line in lines)
    noted = [f for f in findings if f['status'] == 'noted']
    if noted:
        out += ['', '## Noted (never block)', '']
        out.extend(_finding_line(f) for f in noted)
    late = extra.get('late') or []
    if late:
        out += ['', '## Late finds (one line each; never block, never '
                    'carried)', '']
        for find in late:
            out.append(f'* `{find.get("id", "")}` {find["severity"]} '
                       f'{find["item"]}, {_where(find)}: '
                       f'{find.get("evidence", "")}')
    verdicts = cycle.get('verdicts') or {}
    if verdicts:
        out += ['', '## Verdicts', '']
        out.extend(f'* {item}: {verdict}' for item, verdict in
                   sorted(verdicts.items()))
    if extra.get('learn'):
        out += ['', '## Learn from it', '', extra['learn']]
    dropped = extra.get('dropped') or []
    if dropped:
        out += ['', f'## Dropped by code ({len(dropped)})', '']
        out.extend(f'* {d.get("run", "")} {d.get("item")}: {d["why"]}'
                   for d in dropped)
    return mask('\n'.join(out) + '\n', settings.get('secret_patterns'))


def chat_line(target, cycle, output, settings):
    """Returns the one chat line: warnings first, then the request, the state
    and what to do next; masked."""
    parts = [f'WARNING: {warning}' for warning in output['warnings']]
    words = cycle['their_words']
    parts.append('request: ' + ('none (intent not judged)'
                                if words.get('source') == 'none'
                                else words['source']))
    state = output['state']
    parts.append(f'{target} {state} (cycle {output["cycle"]}, round '
                 f'{output["round"]})')
    if output.get('unmarked'):
        parts.append(f'mark {len(output["unmarked"])} finding(s): '
                     f'{userconfig.bin_command()} decide {target} <id> '
                     'fix|contest')
        if cycle['settings'].get('fixer') == 'fresh':
            parts.append('do not edit the work yourself: mark each finding '
                         'fix or contest, and a fresh fixer makes the fixes')
    elif output.get('open'):
        parts.append(f'{len(output["open"])} open')
    if output.get('waiting_for'):
        parts.append(f'waits for you ({output["waiting_for"]})')
    if state == 'waiting_for_person' or state in _ENDED:
        parts.append(f'worth it? type fresheyes worth {target} '
                     'yes|too_much|too_little')
    if output.get('learn'):
        parts.append(output['learn']['next'])
    parts.append(f'report {output["report"]}')
    return mask('fresheyes: ' + ' · '.join(parts),
                settings.get('secret_patterns'))
