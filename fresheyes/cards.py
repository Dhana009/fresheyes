"""Builds what each process receives: its card, prompt and knowledge.

The card has the five labels of the claude-way card (goal, done_means,
touch_only, stop, their_words) plus pass_bar and knowledge (spec.md, Card);
paths in it are relative to the run folder. Each step's card names the
knowledge pages it rests on, copied into the run folder under knowledge/.
"""

import difflib
import math
import os

from fresheyes import kinds
from fresheyes import run as run_lib
from fresheyes import settings as settings_lib
from fresheyes import state

_KNOWLEDGE = ('knowledge', 'reviewing-work')


def knowledge_path(page):
    """Returns a page's path in a run folder."""
    return f'knowledge/{page}.md'


def copy_knowledge(run_folder, pages):
    """Copies the named knowledge pages into a run folder.

    Returns:
        The pages' run-folder paths, in order.

    Raises:
        ValueError: a page does not exist in the plugin.
    """
    paths = []
    for page in pages:
        source = os.path.join(settings_lib.plugin_root(), *_KNOWLEDGE,
                              f'{page}.md')
        text = state.read_text(source)
        if text is None:
            raise ValueError(f'knowledge page missing: {page}')
        relative = knowledge_path(page)
        run_lib.copy_text(run_folder, relative, text)
        paths.append(relative)
    return paths


def write_prompt(run_folder, texts):
    """Writes the system prompt beside the run folder; returns its path.

    The prompt is read by claude itself, not by the process's tools, so it
    stays out of the run folder (which holds only what the process may read)
    and is removed with it.
    """
    path = run_folder + '.prompt.md'
    state.write_text(path, '\n\n'.join(text.strip() for text in texts) + '\n')
    return path


def stop(settings, **extra):
    """Returns the card's stop label."""
    return dict({'deadline_s': settings['deadline_s'],
                 'max_turns': settings['max_turns']}, **extra)


def _named(paths):
    """Returns the work's files named for a goal line."""
    return ', '.join(paths)


def discovery(work, perspective, cycle, settings, knowledge):
    """Returns a discovery reviewer's card.

    Args:
        work: The work (files.Work); its paths are the copies' paths.
        perspective: The perspective (kinds.read_perspective()).
        cycle: The cycle (its pass bar, not_judged items and their_words).
        settings: The cycle's settings.
        knowledge: The run-folder paths of its knowledge pages.
    """
    skip = set(cycle.get('not_judged') or [])
    items = [item for item in perspective['items']
             if item['id'] in cycle['pass_bar']['items'] and
             item['id'] not in skip]
    ids = [item['id'] for item in items]
    card = {
        'goal': f'Judge {_named(work.paths)} against the '
                f'{perspective["name"]} checklist',
        'done_means': 'a verdict for every item ' + ', '.join(ids),
        'touch_only': list(work.paths),
        'stop': stop(settings),
        'their_words': cycle['their_words'],
        'pass_bar': {'blocking': cycle['pass_bar']['blocking'],
                     'items': ids,
                     'severities': cycle['pass_bar']['severities']},
        'knowledge': knowledge,
        'checklist': items,
        'max_findings': settings['max_findings'],
    }
    if work.binary:
        card['not_text'] = sorted(work.binary)
    return card


def perspective_prompt(perspective, settings):
    """Returns (system prompt texts, knowledge pages) for a perspective."""
    common = kinds.perspectives(settings)[kinds.COMMON]
    pages = list(common['knowledge']) + [
        page for page in perspective['knowledge']
        if page not in common['knowledge']]
    return [common['body'], perspective['body']], pages


def step_prompt(step):
    """Returns (system prompt texts, knowledge pages) for a step's file
    (defaults/steps/<step>.md, after the shared _common.md)."""
    folder = os.path.join(kinds.defaults_dir(), 'steps')
    texts = []
    pages = []
    for name in ('_common', step.replace('_', '-')):
        text = state.read_text(os.path.join(folder, f'{name}.md'))
        if text is None:
            raise ValueError(f'step prompt missing: {name}')
        meta, body = kinds.front_matter(text)
        texts.append(body)
        for page in meta.get('knowledge') or []:
            if page not in pages:
                pages.append(page)
    return texts, pages


def fixer_budget(lines, settings, more_room):
    """Returns one file's max_lines: the copy's lines plus the larger of 5
    and lines x fixer_growth rounded up, the whole doubled per more_room."""
    room = max(5, math.ceil(lines * settings['fixer_growth']))
    return (lines + room) * (2 ** more_room)


def fixer_budgets(work, settings, more_room):
    """Returns stop.max_lines: {text file: its budget} (v0.2 spec part 1)."""
    return {path: fixer_budget(len(work.texts[path].splitlines()), settings,
                               more_room) for path in work.text_paths()}


def _bar(cycle):
    """Returns the card's pass_bar label."""
    bar = cycle['pass_bar']
    return {'blocking': bar['blocking'], 'items': bar['items'],
            'severities': bar['severities']}


def shown(finding):
    """Returns a finding as a card shows it."""
    return _shown(finding)


def _shown(finding, proposals=None):
    """Returns a finding as a card shows it."""
    shown = {key: finding.get(key) for key in
             ('id', 'item', 'severity', 'quote', 'absence', 'asked_quote',
              'location', 'evidence')}
    if proposals:
        shown['cause_proposals'] = proposals
    return shown


def fixer(paths, findings, cycle, settings, knowledge, max_lines,
          proposals):
    """Returns the fixer's card.

    Args:
        paths: The copies' paths in the run folder (the work's text files).
        findings: The findings marked fix.
        cycle: The cycle.
        settings: The cycle's settings.
        knowledge: The run-folder paths of its pages.
        max_lines: {file: its size budget}.
        proposals: {finding id: [cause proposals]}.
    """
    return {
        'goal': f'Fix only the listed findings in {_named(paths)}',
        'done_means': 'edited or not_edited for every finding: ' +
                      ', '.join(f['id'] for f in findings),
        'touch_only': list(paths),
        'stop': stop(settings, max_lines=max_lines),
        'their_words': cycle['their_words'],
        'pass_bar': _bar(cycle),
        'knowledge': knowledge,
        'findings': [_shown(f, proposals.get(f['id'])) for f in findings],
    }


def fix_checker(paths, findings, cycle, settings, knowledge):
    """Returns a fix checker's card: its findings, both round copies."""
    previous = [f'previous/{path}' for path in paths]
    current = [f'current/{path}' for path in paths]
    return {
        'goal': f'For each listed finding, is it fixed in {_named(paths)}?',
        'done_means': 'fixed or not_fixed for every finding: ' +
                      ', '.join(f['id'] for f in findings),
        'touch_only': previous + current,
        'previous': previous, 'current': current,
        'stop': stop(settings),
        'their_words': cycle['their_words'],
        'pass_bar': _bar(cycle),
        'knowledge': knowledge,
        'findings': [_shown(f) for f in findings],
    }


def break_checker(paths, cycle, settings, knowledge):
    """Returns the break checker's card; it sees only changes.md."""
    return {
        'goal': f'Find Blocker or Major problems the changes to '
                f'{_named(paths)} created',
        'done_means': 'every problem the changed lines created, each with '
                      'its line; none when nothing broke',
        'touch_only': ['changes.md'],
        'stop': stop(settings),
        'their_words': cycle['their_words'],
        'pass_bar': _bar(cycle),
        'knowledge': knowledge,
        'work_paths': list(paths),
    }


def synthesizer(paths, findings, cycle, settings, knowledge):
    """Returns the synthesizer's card: the blocking findings, without their
    grades (code grades each cause), and the work's copies to read."""
    shown_findings = []
    for finding in findings:
        one = _shown(finding)
        one.pop('severity', None)
        shown_findings.append(one)
    return {
        'goal': f'Group the listed findings in {_named(paths)} by cause',
        'done_means': 'every finding id in exactly one cause: ' +
                      ', '.join(f['id'] for f in findings),
        'touch_only': list(paths),
        'stop': stop(settings),
        'their_words': cycle['their_words'],
        'knowledge': knowledge,
        'findings': shown_findings,
    }


def cause_checker(paths, cause_line, findings, cycle, settings, knowledge):
    """Returns the one checker card of a cause's fix (the v0.5 pilot): is
    each finding fixed, and did this change break anything, naming the
    changed lines behind each break. It reads changes.md and findings.md
    (excerpts), never the whole files."""
    return {
        'goal': f'For each listed finding of one cause, is it fixed in '
                f'{_named(paths)}, and did this change break anything?',
        'done_means': 'fixed or not_fixed for every finding: ' +
                      ', '.join(f['id'] for f in findings) + '; and every '
                      'Blocker or Major problem the change created, each '
                      'with caused_by (changed lines marked * in '
                      'changes.md); no breaks when nothing broke',
        'touch_only': ['changes.md', 'findings.md'],
        'changes': 'changes.md', 'finding_lines': 'findings.md',
        'work_paths': list(paths),
        'outside_lines': 'you see only the changed hunks and the lines each '
                         'finding quotes, not the whole files; name a line '
                         'outside them only by quoting it',
        'stop': stop(settings),
        'their_words': cycle['their_words'],
        'pass_bar': _bar(cycle),
        'knowledge': knowledge,
        'cause': cause_line,
        'findings': [_shown(f) for f in findings],
    }


def cause_finder(target, finding, tries, assumptions, cycle, settings,
                 knowledge):
    """Returns a cause finder's card: the finding, each try, assumptions."""
    return {
        'goal': f'Name the assumption that makes the repairs of '
                f'{finding["id"]} in {target} fail',
        'done_means': 'one assumption, with evidence quoted from the tries',
        'touch_only': [one['copy'] for one in tries] +
                      [one['diff'] for one in tries if one.get('diff')],
        'stop': stop(settings),
        'their_words': cycle['their_words'],
        'pass_bar': _bar(cycle),
        'knowledge': knowledge,
        'finding': _shown(finding),
        'tries': tries,
        'assumptions': assumptions,
    }


def _changes_of_file(previous, current, context, path):
    """Returns (lines of changes.md, changed lines, shown lines) for one
    text file."""
    old, new = previous.splitlines(), current.splitlines()
    matcher = difflib.SequenceMatcher(a=old, b=new, autojunk=False)
    changed = set()
    deleted = {}
    for tag, low, high, start, end in matcher.get_opcodes():
        if tag in ('replace', 'insert'):
            changed.update(range(start + 1, end + 1))
        if tag in ('replace', 'delete') and high - low > end - start:
            deleted[end] = deleted.get(end, 0) + (high - low) - (end - start)
    anchors = set(changed) | {max(1, line) for line in deleted}
    shown = set()
    for line in anchors:
        shown.update(range(max(1, line - context),
                           min(len(new), line + context) + 1))
    if not (changed or deleted):
        return [], changed, shown
    out = [f'## {path}', '']
    previous_line = None
    for line in sorted(shown):
        if previous_line is not None and line != previous_line + 1:
            out.append('...')
        mark = '*' if line in changed else ' '
        out.append(f'{mark} {line:>5} | {new[line - 1]}')
        if line in deleted:
            out.append(f'  ({deleted[line]} line(s) deleted after line '
                       f'{line})')
        previous_line = line
    if 0 in deleted:
        out.append(f'  ({deleted[0]} line(s) deleted at the start)')
    return out + [''], changed, shown


def changes(previous, current, context):
    """Returns (changes.md's text, {file: changed lines}, {file: shown
    lines}).

    Under a heading per changed file: each changed line of the current copy
    (marked *) and up to context lines around it, with its line number in
    the file; deletions are named by the line they followed. A changed file
    that is not text is named, not shown, with no lines.

    Args:
        previous: The previous round's copy (files.Work).
        current: This round's copy (files.Work).
        context: break_context_lines.
    """
    out = ['# Changes', '',
           'Lines marked * changed; the others are context. Numbers are '
           'each file\'s own line numbers.', '']
    changed, shown = {}, {}
    for path in current.paths:
        if path in current.texts and path in previous.texts:
            lines, one_changed, one_shown = _changes_of_file(
                previous.texts[path], current.texts[path], context, path)
            if lines:
                out.extend(lines)
                changed[path], shown[path] = one_changed, one_shown
        elif previous.file_hash(path) != current.file_hash(path):
            out += [f'## {path}', '', '(not text: it changed; not shown)', '']
            changed[path], shown[path] = set(), set()
    return '\n'.join(out).rstrip('\n') + '\n', changed, shown
