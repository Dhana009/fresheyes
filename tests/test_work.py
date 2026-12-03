"""v0.2 phase 1: review ids, --work over several files, kind any, levels,
level_rules, confirm_level and the level ruling, files that are not text."""

import json
import os
import unittest

import scenario
from scenario import FIXER, FIX_CHECK, BREAK, discovery, finding, step
import support  # noqa: F401  pylint: disable=unused-import
from fresheyes import check
from fresheyes import constants
from fresheyes import controller
from fresheyes import levels
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import store as store_lib

_PLAN = 'docs/plan.md'
_SCRIPT = 'tools/backup.sh'
_NOTES = 'docs/notes.md'
_PLAN_TEXT = '# Plan\n\nBack up the database every night.\nKeep 7 copies.\n'
_SCRIPT_TEXT = '#!/bin/sh\npg_dump app > /backups/app.sql\nrm -rf /backups/*\n'
_NOTES_TEXT = '# Notes\n\nRuns at 02:00.\n'
_ASK = 'Write a nightly backup that keeps 7 copies.'
_PNG = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'


def _repeat(answer_step):
    """Returns a plan step that answers every matching call."""
    return dict(answer_step, repeat=True)


def _clean(perspective):
    """Returns a repeating plan step with no findings for a perspective."""
    return _repeat(scenario.clean(perspective))


class WorkTest(unittest.TestCase):
    """review --work: several files, kind any, levels."""

    def setUp(self):
        self.s = scenario.Scenario(self, work='# unused\n')
        for name, text in ((_PLAN, _PLAN_TEXT), (_SCRIPT, _SCRIPT_TEXT),
                           (_NOTES, _NOTES_TEXT)):
            self.s.write(text, name)

    def review(self, target=None, **options):
        """Runs review in the --work form; returns (output, code)."""
        transcript = options.pop('transcript', self.s.transcript)
        return controller.review(self.s.project, target, None,
                                 cwd=self.s.project, options=options,
                                 transcript=transcript)

    def calls(self, word):
        """Returns the fake's calls whose stdin holds a word."""
        return [call for call in self.s.fake.calls() if word in
                call['prompt']]

    def test_a_three_file_review_finds_fixes_and_passes_across_files(self):
        """Harm: the one-file limit (work spread over files never
        reviewed as one)."""
        work = [_PLAN, _SCRIPT, _NOTES]
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'rm -rf /backups/*', 3,
                                      file=_SCRIPT)],
            'correct.inconsistent': [finding('Major', 'Keep 7 copies.', 4,
                                             file=_PLAN)]}))])
        out, code = self.review(work=work, ask=_ASK)
        ident = out['target']
        self.assertRegex(ident, r'^w-[0-9a-f]{8}$')
        self.assertEqual((out['state'], code, out['level']),
                         ('fixing', constants.EXIT_AUTHOR, 'medium'))
        found = store_lib.Store(self.s.project, ident).read_list(1)
        self.assertEqual(sorted(f['location']['file'] for f in found),
                         [_PLAN, _SCRIPT])
        self.assertEqual(store_lib.open_ids(self.s.project, _NOTES), [ident])
        card = self.calls('against the correct checklist')[0]
        self.assertEqual(sorted(json.loads(card['prompt'])['touch_only']),
                         sorted(work))
        self.assertTrue(set(work) <= set(card['files']))
        for one in out['unmarked']:
            controller.decide(self.s.project, ident, one, 'fix',
                              cwd=self.s.project)
        fixed_plan = _PLAN_TEXT.replace('Keep 7 copies.',
                                        'Keep the 7 newest copies.')
        fixed_script = _SCRIPT_TEXT.replace('rm -rf /backups/*',
                                            'ls -t /backups | tail -n +8')
        self.s.fake.plan([
            {'when': [FIXER], 'write': {_PLAN: fixed_plan,
                                        _SCRIPT: fixed_script},
             'answer': {'results': [{'finding': one, 'done': 'edited',
                                     'what': 'fixed'}
                                    for one in out['unmarked']]}},
            _repeat({'when': [FIX_CHECK], 'answer': {'results': [
                {'finding': one, 'result': 'fixed', 'evidence': 'gone'}
                for one in out['unmarked']]}}),
            {'when': [BREAK], 'answer': {'findings': []}}])
        out, code = self.review(ident)
        self.assertEqual((out['state'], code), ('passed', constants.EXIT_DONE))
        self.assertEqual((self.s.read(_PLAN), self.s.read(_SCRIPT),
                          self.s.read(_NOTES)),
                         (fixed_plan, fixed_script, _NOTES_TEXT))
        fixer = json.loads(self.calls(FIXER)[0]['prompt'])
        self.assertEqual(sorted(fixer['touch_only']), sorted(work))
        self.assertEqual(sorted(fixer['stop']['max_lines']), sorted(work))
        changes = self.calls(BREAK)[0]
        self.assertIn('changes.md', changes['files'])
        self.assertEqual(store_lib.open_ids(self.s.project, _NOTES), [])

    def test_a_finding_naming_a_file_outside_the_work_is_dropped(self):
        """Harm: invented locations frozen into the list."""
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [
                finding('Major', 'rm -rf /backups/*', 3, file=_NOTES),
                finding('Major', 'rm -rf /backups/*', 3, file='other.sh'),
                finding('Major', 'rm -rf /backups/*', 3, file=_SCRIPT)]}))])
        out, _ = self.review(work=[_SCRIPT, _NOTES], ask=_ASK)
        found = store_lib.Store(self.s.project, out['target']).read_list(1)
        self.assertEqual([f['location']['file'] for f in found], [_SCRIPT])
        report = state.read_text(out['report'])
        self.assertIn("its file 'other.sh' is not in the work", report)
        self.assertIn('its quote is not in the work', report)

    def test_light_on_a_path_a_rule_makes_strong_runs_strong_and_warns(self):
        """Harm: a risky change reviewed lightly."""
        rules = [{'paths': ['tools/**'], 'words': [], 'min': 'strong'}]
        settings_path = os.path.join(self.s.home, '.claude', 'fresheyes',
                                     'settings.json')
        values = state.read_json(settings_path, {})
        state.write_json(settings_path, dict(values, level_rules=rules))
        self.s.fake.plan([_clean('asked'), _clean('correct'),
                          _clean('harm')])
        out, _ = self.review(work=[_SCRIPT], ask=_ASK, level='light',
                             why='a small script')
        cycle = store_lib.Store(self.s.project, out['target']).latest()
        self.assertEqual((out['level'], out['level_by'], cycle['level_asked']),
                         ('strong', 'rule', 'light'))
        self.assertIn('raised to strong by level_rules', out['warnings'])
        self.assertEqual(cycle['runs'], {'asked': 2, 'correct': 2,
                                         'harm': 2})
        self.assertEqual(len(self.calls('"goal": "Judge')), 6)
        self.assertEqual(levels.floor(rules, ['docs/a.md'],
                                      'tools in the text'), None)
        self.assertEqual(levels.floor(
            [{'words': ['auth'], 'min': 'medium'}], ['x.md'],
            'Change the Auth flow'), 'medium')

    def test_confirm_level_person_waits_and_the_level_ruling_starts_it(self):
        """Harm: the person skipped, or a floor bypassed by a ruling."""
        settings_path = os.path.join(self.s.home, '.claude', 'fresheyes',
                                     'settings.json')
        values = state.read_json(settings_path, {})
        state.write_json(settings_path, dict(
            values, confirm_level='person',
            level_rules=[{'paths': ['tools/**'], 'min': 'medium'}]))
        out, code = self.review(work=[_SCRIPT], ask=_ASK)
        ident = out['target']
        self.assertEqual((out['state'], out['waiting_for'], code),
                         ('waiting_for_person', 'confirm_level',
                          constants.EXIT_PERSON))
        self.assertEqual(self.s.fake.calls(), [])
        with self.assertRaises(controller.ReviewError) as caught:
            controller.rule(self.s.project, ident, 'cycle', 'level', 'light')
        self.assertIn('below the floor medium', str(caught.exception))
        out, _ = controller.rule(self.s.project, ident, 'cycle', 'level',
                                 'strong')
        self.assertEqual((out['state'], out['level'], out['level_by']),
                         ('finding', 'strong', 'person'))
        self.s.fake.plan([_clean('asked'), _clean('correct'),
                          _clean('harm')])
        out, _ = self.review(ident)
        self.assertEqual(out['state'], 'passed')
        self.assertEqual(len(self.calls('"goal": "Judge')), 6)

    def test_a_work_with_a_png_runs_with_fixer_author_and_says_so(self):
        """Harm: a fresh fixer editing a binary file as text."""
        state.write_bytes(os.path.join(self.s.project, 'shots', 'page.png'),
                          _PNG)
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', None, None,
                                      evidence='the Save button is cut off',
                                      file='shots/page.png')]}))])
        out, _ = self.review(work=[_NOTES, 'shots/page.png'], ask=_ASK)
        cycle = store_lib.Store(self.s.project, out['target']).latest()
        self.assertEqual(cycle['settings']['fixer'], 'author')
        self.assertTrue(any(warning.startswith('fixer author') and
                            'shots/page.png' in warning
                            for warning in out['warnings']))
        self.assertIn('fixer author', out['line'])
        found = store_lib.Store(self.s.project, out['target']).read_list(1)
        self.assertEqual([(f['location']['line'], f['quote'])
                          for f in found], [(None, None)])
        call = self.calls('against the correct checklist')[0]
        self.assertIn('shots/page.png', call['files'])
        self.assertEqual(json.loads(call['prompt'])['not_text'],
                         ['shots/page.png'])

    def test_options_after_the_cycle_started_are_refused(self):
        """Harm: a pass bar changed mid-cycle."""
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'rm -rf /backups/*', 3,
                                      file=_SCRIPT)]}))])
        out, _ = self.review(work=[_SCRIPT], ask=_ASK, name='backup')
        self.assertEqual((out['target'], out['state']), ('backup', 'fixing'))
        for extra in ({'level': 'light'}, {'ask': 'something else'},
                      {'checks': ['Is it fast?']}, {'why': 'changed'}):
            with self.assertRaises(controller.ReviewError) as caught:
                self.review(work=[_SCRIPT], name='backup', **extra)
            self.assertIn('open cycle', str(caught.exception))
        out, _ = self.review(work=[_SCRIPT], name='backup')
        self.assertEqual(out['state'], 'fixing')
        out, _ = self.review('backup')
        self.assertEqual(out['state'], 'fixing')

    def test_check_lines_become_the_own_perspective(self):
        """Harm: the agent's own checks never asked."""
        self.s.fake.plan([_clean('asked'), _clean('correct'),
                          _clean('own')])
        out, _ = self.review(work=[_SCRIPT], ask=_ASK,
                             checks=['Does it keep 7 copies?'])
        card = json.loads(self.calls('against the own checklist')[0]['prompt'])
        self.assertEqual(card['checklist'], [
            {'id': 'own.1', 'question': 'Does it keep 7 copies?'}])
        self.assertEqual(out['state'], 'passed')

    def test_effort_is_shifted_and_never_above_high(self):
        """Harm: the owner's cap (high) passed by a strong review."""
        self.assertEqual([levels.shift_effort(one, 1) for one in
                          ('low', 'medium', 'high')],
                         ['medium', 'high', 'high'])
        self.assertEqual([levels.shift_effort(one, -1) for one in
                          ('low', 'medium', 'high')],
                         ['low', 'low', 'medium'])
        settings_path = os.path.join(self.s.home, '.claude', 'fresheyes',
                                     'settings.json')
        values = state.read_json(settings_path, {})
        state.write_json(settings_path, dict(values, steps={
            'discovery': {'model': 'sonnet', 'effort': 'high'}}))
        self.s.fake.plan([_clean('asked'), _clean('correct'),
                          _clean('harm'), _clean('quick')])
        self.review(work=[_SCRIPT], ask=_ASK, level='strong')
        self.review(work=[_NOTES], ask=_ASK, level='light')
        efforts = [call['argv'][call['argv'].index('--effort') + 1]
                   for call in self.calls('"goal": "Judge')]
        self.assertEqual(efforts, ['high'] * 6 + ['medium'])


class LevelsTest(unittest.TestCase):
    """Levels in the kinds: check, and the v0.1 form."""

    def test_check_refuses_a_level_without_the_request_perspective(self):
        """Harm: a round that cannot start (no request perspective, or more
        processes than max_runs)."""
        s = scenario.Scenario(self)
        folder = os.path.join(s.home, '.claude', 'fresheyes', 'kinds')
        state.write_json(os.path.join(folder, 'loose.json'), {
            'name': 'loose', 'paths': ['loose/*.md'],
            'levels': {'light': {'perspectives': ['correct'], 'runs': 1},
                       'medium': {'perspectives': ['asked', 'correct'],
                                  'runs': 1},
                       'strong': {'perspectives': ['asked', 'correct',
                                                   'harm'], 'runs': 4}}})
        result = check.run(settings_lib.load(s.project), s.project)
        problems = ' | '.join(result['problems'])
        self.assertFalse(result['ok'])
        self.assertIn('kind loose: level light has no request perspective',
                      problems)
        self.assertIn('kind loose: level strong needs 12 processes, more '
                      'than max_runs 9', problems)
        self.assertNotIn('kind any', problems)
        self.assertNotIn('kind requirements', problems)

    def test_review_of_a_requirements_file_still_works_with_levels(self):
        """Harm: v0.1 users broken by the levels."""
        s = scenario.Scenario(self, kinds={})
        s.fake.plan([scenario.clean('intent'), scenario.clean('ears'),
                     scenario.clean('whole-list')])
        out, code = s.review()
        self.assertEqual((out['target'], out['state'], code),
                         (scenario.TARGET, 'passed', constants.EXIT_DONE))
        cycle = s.cycle()
        self.assertEqual((cycle['level'], cycle['level_by'],
                          cycle['perspectives'], cycle['round_cap']),
                         ('medium', 'default',
                          ['intent', 'ears', 'whole-list'], 3))
        self.assertEqual(out['warnings'], [])


if __name__ == '__main__':
    unittest.main()
