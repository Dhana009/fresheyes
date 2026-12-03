"""v0.3: the learn step, fresheyes learned, the Stop reminder, the weekly
count and the skill-creator dependency."""

import contextlib
import io
import json
import os
import unittest

import scenario
from scenario import TARGET, fixer, fix_check, break_check, mark_all, FIXED
import support
from fresheyes import cli
from fresheyes import hook_stop
from fresheyes import learn
from fresheyes import log
from fresheyes import state
from fresheyes import weekly

ONE = 'c1-r1-ears-1'
TWO = 'c1-r1-ears-2'
_SESSION = {'session': 's1'}


def _passed_with_fixes(test, **settings):
    """Returns a scenario whose cycle 1 passed with ONE and TWO fixed, and
    the last review's output."""
    s = scenario.Scenario(test, **settings)
    s.fake.plan(scenario.round_one_two_findings())
    s.review(options=dict(_SESSION))
    mark_all(s)
    s.fake.plan([fixer(FIXED, [ONE, TWO]),
                 fix_check({ONE: 'fixed', TWO: 'fixed'}), break_check()])
    out, _ = s.review(options=dict(_SESSION))
    test.assertEqual(out['state'], 'passed')
    return s, out


def _waiting(s):
    """Returns learn-waiting.json's entries."""
    return state.read_json(learn.waiting_path(s.project), [])


def _file(s, name):
    """Writes a file under the project; returns its path."""
    s.write('x\n', name)
    return os.path.join(s.project, *name.split('/'))


def _settings(home, **values):
    """Adds values to the user's settings in a home folder."""
    path = os.path.join(home, '.claude', 'fresheyes', 'settings.json')
    state.write_json(path, dict(state.read_json(path, {}), **values))


def _stop(s, session):
    """Runs the Stop hook; returns its output as a dict, or {}."""
    raw = json.dumps({'session_id': session, 'cwd': s.project})
    text, code = hook_stop.main(raw, {})
    s.test.assertEqual(code, 0)
    return json.loads(text) if text else {}


class StepTest(unittest.TestCase):
    """The step is shown when a review that fixed something ends."""

    def test_a_pass_with_fixes_shows_the_step_and_waits(self):
        """Harm: the skill that made the mistake never hears of it."""
        s, out = _passed_with_fixes(self)
        self.assertEqual(out['learn']['fixed'], [ONE, TWO])
        self.assertIn(f'learned {TARGET} --source', out['line'])
        self.assertIn('## Learn from it', s.report())
        self.assertEqual(s.cycle()['learn'], 'waiting')
        self.assertEqual(_waiting(s), [{'id': TARGET, 'cycle': 1,
                                        'session': 's1', 'reminded': False}])

    def test_a_pass_with_nothing_fixed_shows_no_step(self):
        """Harm: asking about a source when nothing was wrong."""
        s = scenario.Scenario(self)
        s.fake.plan([scenario.clean('intent'), scenario.clean('ears')])
        out, _ = s.review()
        self.assertEqual(out['state'], 'passed')
        self.assertIsNone(out['learn'])
        self.assertIsNone(s.cycle()['learn'])
        self.assertFalse(os.path.exists(learn.waiting_path(s.project)))

    def test_learn_step_off_shows_no_step(self):
        """Harm: a setting ignored."""
        s, out = _passed_with_fixes(self, learn_step='off')
        self.assertIsNone(out['learn'])
        self.assertNotIn('Learn from it', s.report())


class AnswerTest(unittest.TestCase):
    """fresheyes learned records the answer once."""

    def test_source_is_recorded_logged_and_leaves_the_list(self):
        """Harm: an answer lost, or the reminder repeated after it."""
        s, _ = _passed_with_fixes(self)
        skill = _file(s, 'skills/notes/SKILL.md')
        case = os.path.dirname(_file(s, 'evals/tested/prompt.md'))
        out = learn.answer(s.project, TARGET, {'source': skill, 'test': case})
        self.assertEqual((out['learn'], out['source'], out['test']),
                         ('source', os.path.realpath(skill),
                          os.path.realpath(case)))
        self.assertEqual(s.cycle()['learn'], 'source')
        self.assertEqual(_waiting(s), [])
        line = [one for one in log.read(1) if one['event'] == 'learned'][-1]
        self.assertEqual((line['answer'], line['fixed'], line['cycle']),
                         ('source', 2, 1))

    def test_none_needs_why_and_why_is_masked(self):
        """Harm: a bare "none" with no reason; a key written to the log."""
        s, _ = _passed_with_fixes(self)
        with self.assertRaises(ValueError):
            learn.answer(s.project, TARGET, {'none': True})
        out = learn.answer(s.project, TARGET, {
            'none': True, 'why': 'hand written; token=abc123'},
            patterns=['token=\\S+'])
        self.assertEqual(out['learn'], 'none')
        self.assertNotIn('abc123', s.cycle()['learn_why'])

    def test_bad_answers_are_refused(self):
        """Harm: a wrong answer recorded as the truth."""
        s = scenario.Scenario(self)
        s.fake.plan(scenario.round_one_two_findings())
        s.review()
        skill = _file(s, 'skills/notes/SKILL.md')
        with self.assertRaises(ValueError):  # the cycle is still open
            learn.answer(s.project, TARGET, {'source': skill})
        s, _ = _passed_with_fixes(self)
        skill = _file(s, 'skills/notes/SKILL.md')
        for options in ({}, {'source': skill, 'none': True, 'why': 'x'},
                        {'source': os.path.join(s.project, 'missing.md')},
                        {'none': True, 'why': 'x', 'test': skill}):
            with self.assertRaises(ValueError):
                learn.answer(s.project, TARGET, options)
        learn.answer(s.project, TARGET, {'source': skill})
        with self.assertRaisesRegex(ValueError, 'already answered'):
            learn.answer(s.project, TARGET, {'source': skill})

    def test_the_command_exits_2_on_a_bad_answer(self):
        """Harm: an agent told it worked when it did not."""
        s, _ = _passed_with_fixes(self)
        environ = {'CLAUDE_PROJECT_DIR': s.project}
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            code = cli.main(['learned', TARGET, '--none'], environ)
        self.assertEqual(code, 2)
        self.assertIn('--why', printed.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            code = cli.main(['learned', TARGET, '--none', '--why', 'typed'],
                            environ)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(printed.getvalue())['learn'], 'none')


class ReminderTest(unittest.TestCase):
    """The Stop hook reminds the agent once."""

    def test_it_stops_the_turn_once_then_lets_it_end(self):
        """Harm: no answer ever given; or a turn that can never end."""
        s, _ = _passed_with_fixes(self)
        first = _stop(s, 's1')
        self.assertEqual(first['decision'], 'block')
        self.assertIn(f'learned {TARGET} --source', first['reason'])
        self.assertNotIn('decision', _stop(s, 's1'))

    def test_other_sessions_are_not_reminded(self):
        """Harm: another agent stopped for a review it never ran."""
        s, _ = _passed_with_fixes(self)
        self.assertNotIn('decision', _stop(s, 's2'))
        self.assertEqual(_stop(s, 's1')['decision'], 'block')

    def test_note_tells_the_person_and_off_does_nothing(self):
        """Harm: a setting ignored."""
        s, _ = _passed_with_fixes(self)
        _settings(s.home, learn_step='off')
        out = _stop(s, 's1')
        self.assertNotIn('decision', out)
        self.assertNotIn('ended with fixes', out.get('systemMessage', ''))
        _settings(s.home, learn_step='note')
        out = _stop(s, 's1')
        self.assertNotIn('decision', out)
        self.assertIn('ended with fixes', out['systemMessage'])


class WeeklyTest(unittest.TestCase):
    """The weekly report counts what the step did."""

    def test_both_shares_and_their_rules(self):
        """Harm: no way to see whether skills improve."""
        lines = [
            {'event': 'cycle_end', 'project': 'p', 'id': 'a', 'cycle': 1,
             'fixed': 2},
            {'event': 'cycle_end', 'project': 'p', 'id': 'b', 'cycle': 1,
             'fixed': 1},
            {'event': 'cycle_end', 'project': 'p', 'id': 'c', 'cycle': 1,
             'fixed': 0},
            {'event': 'learned', 'project': 'p', 'id': 'a', 'cycle': 1,
             'answer': 'source'}]
        numbers = weekly.measures(lines, 14)
        self.assertEqual(numbers['metrics']['source_fixed_share'], 0.5)
        self.assertEqual(numbers['metrics']['learn_unanswered_share'], 0.5)
        self.assertEqual(numbers['totals']['with_fixes'], 2)
        names = [rule['metric'] for rule in weekly.rules()]
        self.assertIn('source_fixed_share', names)
        self.assertIn('learn_unanswered_share', names)
        self.assertIn('## Learning from findings',
                      weekly.build(lines, 7, 14, '2026-12-03'))


class DependencyTest(unittest.TestCase):
    """Installing fresheyes brings skill-creator."""

    def test_the_manifests_declare_and_allow_skill_creator(self):
        """Harm: the agent has no tool to fix the skill well."""
        folder = os.path.join(support.REPO_ROOT, '.claude-plugin')
        with open(os.path.join(folder, 'plugin.json'),
                  encoding='utf-8') as handle:
            plugin = json.load(handle)
        with open(os.path.join(folder, 'marketplace.json'),
                  encoding='utf-8') as handle:
            market = json.load(handle)
        self.assertIn({'name': 'skill-creator',
                       'marketplace': 'claude-plugins-official'},
                      plugin['dependencies'])
        self.assertIn('claude-plugins-official',
                      market['allowCrossMarketplaceDependenciesOn'])
        with open(os.path.join(support.REPO_ROOT, 'defaults',
                               'settings.json'), encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['learn_step'], 'ask')


if __name__ == '__main__':
    unittest.main()
