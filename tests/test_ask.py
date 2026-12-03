"""v0.2 phase 2: the guide in the session's context, and the ask when a
subagent's task sounds like a review."""

import json
import os
import unittest
from unittest import mock

import scenario
import support
from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_session_start
from fresheyes import hook_subagent
from fresheyes import log
from fresheyes import state
from fresheyes import store as store_lib

_TASK = {'description': 'Review the backup script',
         'prompt': 'Read tools/backup.sh and find bugs in it.'}
_OTHER = {'description': 'Rename a folder',
          'prompt': 'Move docs/old to docs/new and fix the links.'}


def _settings(home, **values):
    """Adds values to the user's settings in a home folder."""
    path = os.path.join(home, '.claude', 'fresheyes', 'settings.json')
    state.write_json(path, dict(state.read_json(path, {}), **values))


class GuideTest(unittest.TestCase):
    """The guide reaches every session, and never a reviewer."""

    def setUp(self):
        self.home = scenario.Scenario(self).home
        self.project = support.new_project(self)

    def context(self, source, environ=None):
        """Runs the SessionStart hook; returns its additionalContext."""
        raw = json.dumps({'source': source, 'cwd': self.project,
                          'session_id': 's1'})
        text, code = hook_session_start.main(environ or {}, raw)
        self.assertEqual(code, 0)
        if not text:
            return None
        return json.loads(text)['hookSpecificOutput']['additionalContext']

    def test_the_guide_is_in_context_at_startup_and_after_compact(self):
        """Harm: agents never told that fresheyes is the review system."""
        for source in ('startup', 'resume', 'clear', 'compact'):
            text = self.context(source)
            self.assertIn('fresheyes: the review system here', text)
            self.assertIn(os.path.join(support.REPO_ROOT, 'bin', 'fresheyes')
                          + ' review --work', text)
        guide = state.read_text(os.path.join(support.REPO_ROOT, 'defaults',
                                             'guide.md'))
        self.assertLessEqual(len(guide.splitlines()), 40)

    def test_the_guide_is_not_in_an_inner_process_or_when_off(self):
        """Harm: reviewers biased by the guide; a setting ignored."""
        self.assertIsNone(self.context('startup', {constants.INNER_ENV: '1'}))
        _settings(self.home, guide=False)
        self.assertIsNone(self.context('startup'))


class AskTest(unittest.TestCase):
    """The ask on a subagent that sounds like a review."""

    def setUp(self):
        self.home = scenario.Scenario(self).home
        self.project = support.new_project(self)

    def start(self, task, session='s1'):
        """Runs the hook for one subagent start; returns its answer."""
        raw = json.dumps({'tool_name': 'Agent', 'tool_input': task,
                          'cwd': self.project, 'session_id': session})
        text, code = hook_subagent.main(raw, {})
        self.assertEqual(code, 0)
        return json.loads(text) if text else None

    def test_a_review_task_is_denied_once_and_passes_the_second_time(self):
        """Harm: an agent blocked for ever by the ask; a way around the ask
        that is not counted."""
        answer = self.start(_TASK)['hookSpecificOutput']
        self.assertEqual(answer['permissionDecision'], 'deny')
        reason = answer['permissionDecisionReason']
        self.assertTrue(reason.startswith(
            'fresheyes asks: is this subagent a review of work?'))
        self.assertIn('"review"', reason)
        self.assertIn('"find bugs"', reason)
        self.assertIn('review --work', reason)
        self.assertIn('description starting "Not a review:"', reason)
        self.assertNotIn('same subagent again', reason)
        self.assertLess(len(reason.splitlines()), 12)
        self.assertIsNone(self.start(_TASK))
        events = [(e['event'], e.get('words')) for e in log.read(1)]
        self.assertEqual(events, [('ask', ['review', 'find bugs']),
                                  ('ask_passed', None)])
        entry = log.read(1)[0]
        self.assertNotIn('backup', json.dumps(entry))
        self.assertEqual(entry['project'], self.project)
        self.assertIsNotNone(self.start(_TASK, session='s2'))

    def test_not_a_review_passes_as_declined(self):
        """Harm: an agent blocked when its task is not a review; an answer
        counted as a way around the ask."""
        self.start(_TASK)
        declined = dict(_TASK, description='Not a review: rename the '
                                           'review folder')
        self.assertIsNone(self.start(declined))
        self.assertIsNone(self.start(dict(declined, description='not a '
                                          'REVIEW: check out main')))
        self.assertEqual([e['event'] for e in log.read(1)],
                         ['ask', 'ask_declined', 'ask_declined'])

    def test_a_task_without_a_review_word_passes_with_no_log_line(self):
        """Harm: asking about every subagent."""
        self.assertIsNone(self.start(_OTHER))
        self.assertIsNone(self.start({'description': 'Checkout the branch',
                                      'prompt': 'git checkout main'}))
        self.assertEqual(log.read(1), [])

    def test_note_and_off_never_deny(self):
        """Harm: the ask_on_subagent setting ignored."""
        _settings(self.home, ask_on_subagent='note')
        self.assertIsNone(self.start(_TASK))
        self.assertEqual([e['event'] for e in log.read(1)], ['ask_noted'])
        _settings(self.home, ask_on_subagent='off')
        self.assertIsNone(self.start(dict(_TASK, prompt='Audit it.')))
        self.assertEqual(len(log.read(1)), 1)

    def test_a_hook_error_lets_the_task_start_and_writes_errors_log(self):
        """Harm: a broken hook stopping the agent's work."""
        with mock.patch.object(hook_subagent.settings_lib, 'load',
                               side_effect=RuntimeError('boom')):
            self.assertIsNone(self.start(_TASK))
        errors = state.read_text(state.user_file(log.ERRORS))
        self.assertIn('hook_subagent: RuntimeError: boom', errors)

    def test_the_hook_does_nothing_inside_a_fresheyes_process(self):
        """Harm: reviewers asked about their own subagents."""
        raw = json.dumps({'tool_name': 'Agent', 'tool_input': _TASK,
                          'cwd': self.project, 'session_id': 's1'})
        self.assertEqual(hook_subagent.main(raw, {constants.INNER_ENV: '1'}),
                         ('', 0))
        self.assertEqual(log.read(1), [])

    def test_a_review_started_after_an_ask_records_after_ask(self):
        """Harm: no way to tell whether the ask led to a review."""
        s = scenario.Scenario(self)
        s.fake.plan([scenario.clean('intent'), scenario.clean('ears')])
        s.review()
        self.assertFalse(s.store.read_cycle(1)['after_ask'])
        raw = json.dumps({'tool_name': 'Task', 'tool_input': _TASK,
                          'cwd': s.project, 'session_id': 's9'})
        hook_subagent.main(raw, {})
        s.write('# Notes\n', 'notes.md')
        s.fake.plan([scenario.clean('asked'), scenario.clean('correct')])
        out, _ = controller.review(s.project, None, cwd=s.project, options={
            'work': ['notes.md'], 'ask': 'notes', 'session': 's9'})
        cycle = store_lib.Store(s.project, out['target']).latest()
        self.assertTrue(cycle['after_ask'])


if __name__ == '__main__':
    unittest.main()
