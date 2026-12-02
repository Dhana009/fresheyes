"""Builds what each process receives: its card, prompt and knowledge.

The card has the five labels of the claude-way card (goal, done_means,
touch_only, stop, their_words) plus pass_bar and knowledge (spec.md, Card);
paths in it are relative to the run folder. Each step's card names the
knowledge pages it rests on, copied into the run folder under knowledge/.
"""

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


def discovery(target, perspective, cycle, settings, knowledge):
    """Returns a discovery reviewer's card.

    Args:
        target: The work's project-relative path.
        perspective: The perspective (kinds.read_perspective()).
        cycle: The cycle (its pass bar and their_words).
        settings: The cycle's settings.
        knowledge: The run-folder paths of its knowledge pages.
    """
    items = [item for item in perspective['items']
             if item['id'] in cycle['pass_bar']['items']]
    ids = [item['id'] for item in items]
    return {
        'goal': f'Judge {target} against the {perspective["name"]} '
                'checklist',
        'done_means': 'a verdict for every item ' + ', '.join(ids),
        'touch_only': [target],
        'stop': stop(settings),
        'their_words': cycle['their_words'],
        'pass_bar': {'blocking': cycle['pass_bar']['blocking'],
                     'items': ids,
                     'severities': cycle['pass_bar']['severities']},
        'knowledge': knowledge,
        'checklist': items,
        'max_findings': settings['max_findings'],
    }


def perspective_prompt(perspective, settings):
    """Returns (system prompt texts, knowledge pages) for a perspective."""
    common = kinds.perspectives(settings)[kinds.COMMON]
    pages = list(common['knowledge']) + [
        page for page in perspective['knowledge']
        if page not in common['knowledge']]
    return [common['body'], perspective['body']], pages
