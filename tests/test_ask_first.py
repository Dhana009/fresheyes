"""v0.4.1: automatic review asks the person first (spec.md, Ask first)."""

import json
import os
import unittest

import scenario
from scenario import clean, round_one_two_findings, TARGET
import support
from fresheyes import controller
from fresheyes import hook_queue
from fresheyes import hook_review
from fresheyes import hook_stop
from fresheyes import queue
from fresheyes import settings as settings_lib
from fresheyes import userconfig


def _write_event(s):
    return json.dumps({'tool_name': 'Write', 'cwd': s.project,
                       'session_id': 'sess', 'tool_input': {
                           'file_path': os.path.join(s.project, TARGET)}})


def _quick_stop(s):
    """Runs the quick Stop hook; returns its output as a dict."""
    out, code = hook_stop.main(json.dumps(s.stop_event()),
                               support.clean_environ())
    assert code == 0
    return json.loads(out) if out else {}


def _background_stop(s):
    return hook_review.handle(s.stop_event(), support.clean_environ())


class AskFirstTest(unittest.TestCase):
    """With the default 'ask', a written file is never reviewed unasked."""

    def test_a_written_requirements_file_asks_once_and_runs_nothing(self):
        """Harm: a review the person never agreed to, run on every save."""
        s = scenario.Scenario(self)
        hook_queue.main(_write_event(s), support.clean_environ())
        background = _background_stop(s)
        quick = _quick_stop(s)
        self.assertIsNone(background)
        self.assertEqual(quick['decision'], 'block')
        self.assertEqual(
            quick['reason'],
            f'fresheyes: {TARGET} was written. Ask the person in one line '
            f'whether to review it now; on yes run '
            f'{userconfig.bin_command()} review {TARGET}; on no do nothing.')
        self.assertEqual(s.fake.calls(), [])
        self.assertIsNone(s.store.latest())

    def test_the_next_stop_does_not_ask_again(self):
        """Harm: the person asked about one file at every turn's end."""
        s = scenario.Scenario(self)
        hook_queue.main(_write_event(s), support.clean_environ())
        _quick_stop(s)
        self.assertEqual(_quick_stop(s), {})

    def test_the_same_content_saved_again_does_not_ask_again(self):
        """Harm: the person asked twice about one change."""
        s = scenario.Scenario(self)
        hook_queue.main(_write_event(s), support.clean_environ())
        _quick_stop(s)
        hook_queue.main(_write_event(s), support.clean_environ())
        self.assertEqual(_quick_stop(s), {})

    def test_a_new_change_asks_again(self):
        """Harm: a later change of the file never offered for review."""
        s = scenario.Scenario(self)
        hook_queue.main(_write_event(s), support.clean_environ())
        _quick_stop(s)
        s.write(scenario.WORK + '4. It shall log each save.\n')
        hook_queue.main(_write_event(s), support.clean_environ())
        self.assertEqual(_quick_stop(s)['decision'], 'block')

    def test_an_open_review_goes_on_in_the_background(self):
        """Harm: a review the person started stalled at each step by a
        question it already answered."""
        s = scenario.Scenario(self)
        s.fake.plan(round_one_two_findings())
        s.review()
        controller.decide(s.project, TARGET, 'c1-r1-ears-1', 'fix',
                          cwd=s.project)
        controller.decide(s.project, TARGET, 'c1-r1-ears-2', 'fix',
                          cwd=s.project)
        s.fake.plan([scenario.fixer(scenario.FIXED),
                     scenario.fix_check({'c1-r1-ears-1': 'fixed',
                                         'c1-r1-ears-2': 'fixed'}),
                     scenario.break_check()])
        quick = _quick_stop(s)
        _background_stop(s)
        self.assertNotIn('decision', quick)
        self.assertEqual(s.cycle()['state'], 'passed')

    def test_a_file_just_reviewed_is_not_asked_about(self):
        """Harm: the person asked to review what was just reviewed."""
        s = scenario.Scenario(self)
        hook_queue.main(_write_event(s), support.clean_environ())
        s.fake.plan([clean('intent'), clean('ears')])
        s.review()
        self.assertEqual(_quick_stop(s), {})


class ModeTest(unittest.TestCase):
    """auto_review's three values, and v0.4.0's two."""

    def test_off_queues_nothing_and_asks_nothing(self):
        """Harm: a review or a question the person turned off."""
        s = scenario.Scenario(self, auto_review='off')
        hook_queue.main(_write_event(s), support.clean_environ())
        self.assertEqual(queue.targets(s.project), [])
        self.assertEqual(_quick_stop(s), {})

    def test_on_reviews_a_new_file_in_the_background_without_asking(self):
        """Harm: the person who chose 'on' asked anyway."""
        s = scenario.Scenario(self, auto_review='on')
        hook_queue.main(_write_event(s), support.clean_environ())
        s.fake.plan([clean('intent'), clean('ears')])
        quick = _quick_stop(s)
        _background_stop(s)
        self.assertNotIn('decision', quick)
        self.assertEqual(s.cycle()['state'], 'passed')

    def test_v040_true_and_false_read_as_on_and_off(self):
        """Harm: a person's saved true or false changing meaning."""
        self.assertEqual(settings_lib.auto_review({'auto_review': True}),
                         'on')
        self.assertEqual(settings_lib.auto_review({'auto_review': False}),
                         'off')
        self.assertEqual(settings_lib.auto_review({'auto_review': 'true'}),
                         'on')
        self.assertEqual(settings_lib.auto_review({'auto_review': 'false'}),
                         'off')

    def test_the_default_is_ask(self):
        """Harm: a fresh install reviewing every save unasked."""
        self.assertEqual(settings_lib.auto_review(settings_lib.defaults()),
                         'ask')


if __name__ == '__main__':
    unittest.main()
