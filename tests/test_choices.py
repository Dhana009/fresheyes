"""v0.4.1: the agent chooses model and effort, within the person's limits
(spec.md, Model and effort)."""

import unittest

import scenario
from scenario import clean
from fresheyes import controller
from fresheyes import settings as settings_lib


def _discovery_argv(s):
    """Returns the argv of the last process: a clean review runs only
    reviewers."""
    return s.fake.calls()[-1]['argv']


def _flag(argv, name):
    return argv[argv.index(name) + 1]


class ChoicesTest(unittest.TestCase):
    """--model and --effort per role."""

    def test_a_model_chosen_for_the_reviewers_is_the_one_they_run_on(self):
        """Harm: the agent's choice silently ignored."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), clean('ears')])
        s.review(options={'models': ['reviewers=haiku']})
        self.assertEqual(_flag(_discovery_argv(s), '--model'), 'haiku')

    def test_a_chosen_effort_is_not_moved_by_the_level(self):
        """Harm: the agent asks for medium and the strong level runs high."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), clean('ears'), clean('intent'),
                     clean('ears')])
        s.review(options={'level': 'strong', 'efforts': ['reviewers=medium']})
        self.assertEqual(_flag(_discovery_argv(s), '--effort'), 'medium')

    def test_a_model_above_max_model_is_refused_naming_the_limit(self):
        """Harm: the agent spending more than the person allows."""
        s = scenario.Scenario(self, max_model='sonnet')
        with self.assertRaises(controller.ReviewError) as caught:
            s.review(options={'models': ['reviewers=opus']})
        self.assertIn('--model reviewers=opus is above the limit max_model '
                      'sonnet', str(caught.exception))
        self.assertEqual(s.fake.calls(), [])

    def test_an_effort_above_max_effort_is_refused_naming_the_limit(self):
        """Harm: the agent thinking longer than the person allows."""
        s = scenario.Scenario(self, max_effort='medium')
        with self.assertRaises(controller.ReviewError) as caught:
            s.review(options={'efforts': ['fixer=high']})
        self.assertIn('--effort fixer=high is above the limit max_effort '
                      'medium', str(caught.exception))
        self.assertEqual(s.fake.calls(), [])

    def test_an_unknown_role_is_refused(self):
        """Harm: a typo that silently changes nothing."""
        s = scenario.Scenario(self)
        with self.assertRaises(controller.ReviewError) as caught:
            s.review(options={'models': ['reviewer=haiku']})
        self.assertIn("unknown role 'reviewer'", str(caught.exception))


class DefaultsTest(unittest.TestCase):
    """Reviewing runs on opus by default, the fixer on sonnet."""

    def test_reviewers_and_checkers_default_to_opus_and_the_fixer_to_sonnet(
            self):
        """Harm: reviews run on a weaker model than the owner chose."""
        steps = settings_lib.defaults()['steps']
        self.assertEqual(
            {name: (conf['model'], conf['effort'])
             for name, conf in steps.items()},
            {'discovery': ('opus', 'medium'), 'fixer': ('sonnet', 'medium'),
             'fix_checker': ('opus', 'medium'),
             'break_checker': ('opus', 'medium'),
             'cause_finder': ('opus', 'medium'),
             'synthesizer': ('opus', 'medium'),
             'cause_checker': ('sonnet', 'medium')})
        defaults = settings_lib.defaults()
        self.assertEqual((defaults['max_model'], defaults['max_effort']),
                         ('opus', 'high'))

    def test_a_default_above_the_limit_is_lowered_and_said(self):
        """Harm: a limit the person set ignored, or lowered in silence."""
        s = scenario.Scenario(self, max_model='sonnet')
        s.fake.plan([clean('intent'), clean('ears')])
        out, _ = s.review()
        self.assertEqual(_flag(_discovery_argv(s), '--model'), 'sonnet')
        self.assertIn('discovery model opus lowered to sonnet (max_model)',
                      out['warnings'])

    def test_a_settings_model_with_no_family_word_is_held_to_the_limit(self):
        """Harm: a model name the limit cannot rank slipping past it."""
        s = scenario.Scenario(self, steps={'discovery': {'model': 'mystery'}})
        s.fake.plan([clean('intent'), clean('ears')])
        out, _ = s.review()
        self.assertEqual(_flag(_discovery_argv(s), '--model'), 'opus')
        self.assertIn('discovery model mystery lowered to opus (max_model)',
                      out['warnings'])


if __name__ == '__main__':
    unittest.main()
