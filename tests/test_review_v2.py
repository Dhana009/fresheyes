"""v0.2 code review cycle 1 (docs/review/v0.2-code-cycle1.md): a test per
finding V1-V15 but V2 (test_measure.py) and V7, V8 (hub.test.tsx)."""

import json
import os
import threading
import unittest

import scenario
from scenario import BREAK, FIXER, discovery, finding, step
import support  # noqa: F401  pylint: disable=unused-import
from fresheyes import cli
from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_queue
from fresheyes import hook_session_start
from fresheyes import kinds
from fresheyes import log
from fresheyes import queue
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import store as store_lib
from fresheyes import weekly

_A, _B, _PNG = 'docs/a.md', 'docs/b.md', 'shots/page.png'
_A_TEXT = '# A\n\nThe job runs at 02:00.\nIt keeps 7 copies.\n'
_B_TEXT = '# B\n\nCopies go to /backups.\n'
_PNG_BYTES = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x01'


def _clean(perspective):
    """Returns a repeating plan step with no findings."""
    return dict(scenario.clean(perspective), repeat=True)


def _user_settings(home, **values):
    """Adds values to the user's fresheyes settings."""
    path = os.path.join(home, '.claude', 'fresheyes', 'settings.json')
    state.write_json(path, dict(state.read_json(path, {}), **values))


class ReviewFixesTest(unittest.TestCase):
    """V1, V3-V6, V10-V12, V14: the loop over several files."""

    def setUp(self):
        self.s = scenario.Scenario(self, work='# unused\n')
        self.s.write(_A_TEXT, _A)
        self.s.write(_B_TEXT, _B)
        state.write_bytes(os.path.join(self.s.project, *_PNG.split('/')),
                          _PNG_BYTES)

    def review(self, target=None, **options):
        """Runs review in the --work form."""
        transcript = options.pop('transcript', self.s.transcript)
        return controller.review(self.s.project, target, None,
                                 cwd=self.s.project, options=options,
                                 transcript=transcript)

    def mark_all(self, out):
        """Marks every unmarked finding fix."""
        for ident in out['unmarked']:
            controller.decide(self.s.project, out['target'], ident, 'fix',
                              cwd=self.s.project)

    def test_a_work_file_deleted_while_the_fixer_runs_writes_nothing(self):
        """Harm: the author's work lost under the fixer's copy, and a deleted
        file brought back (V1)."""
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'It keeps 7 copies.', 4,
                                      file=_A)]}))])
        out, _ = self.review(work=[_A, _B], ask='a backup')
        self.mark_all(out)
        self.s.fake.plan([{'when': [FIXER],
                           'write': {_A: _A_TEXT.replace('7', 'the 7 newest')},
                           'remove': [os.path.join(self.s.project, _B)],
                           'answer': {'results': []}}])
        out, _ = self.review(out['target'])
        self.assertEqual(out['state'], 'incomplete')
        self.assertEqual(self.s.read(_A), _A_TEXT)
        self.assertFalse(os.path.exists(os.path.join(self.s.project, _B)))

    def test_a_new_cycle_after_cycle_cap_waits_for_the_persons_level(self):
        """Harm: the person skipped when a cycle restarts (V3)."""
        _user_settings(self.s.home, confirm_level='person', cycle_cap=0)
        out, _ = self.review(work=[_A], ask='a backup')
        self.assertEqual(out['waiting_for'], 'cycle_cap')
        out, _ = controller.rule(self.s.project, out['target'], 'cycle',
                                 'new_cycle')
        self.assertEqual((out['state'], out['waiting_for']),
                         ('waiting_for_person', 'confirm_level'))
        self.assertEqual(self.s.fake.calls(), [])

    def test_a_cycle_after_a_rewrite_waits_for_the_persons_level(self):
        """Harm: the person skipped when a rewrite restarts a cycle (V3)."""
        _user_settings(self.s.home, confirm_level='person')
        out, _ = self.review(work=[_A], ask='a backup')
        ident = out['target']
        controller.rule(self.s.project, ident, 'cycle', 'level', 'medium')
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'It keeps 7 copies.', 4,
                                      file=_A)]}))])
        out, _ = self.review(ident)
        self.assertEqual(out['state'], 'fixing')
        self.s.write(_A_TEXT + 'A new section.\n', _A)
        out, _ = self.review(ident)
        self.assertEqual((out['cycle'], out['state'], out['waiting_for']),
                         (2, 'waiting_for_person', 'confirm_level'))

    def test_two_problems_seen_in_one_image_stay_two_findings(self):
        """Harm: a real problem in a picture merged away (V4)."""
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [
                finding('Major', None, None, file=_PNG,
                        evidence='The Save button is cut off.'),
                finding('Major', None, None, file=_PNG,
                        evidence='the save  button is cut off.'),
                finding('Major', None, None, file=_PNG,
                        evidence='The title overlaps the logo.')]}))])
        out, _ = self.review(work=[_PNG], ask='a page')
        found = store_lib.Store(self.s.project, out['target']).read_list(1)
        self.assertEqual(len(found), 2)

    def test_a_break_finding_on_an_image_never_blocks(self):
        """Harm: a finding on a file the break checker never saw blocking
        the review (V5)."""
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'It keeps 7 copies.', 4,
                                      file=_A),
                              finding('Major', None, None, file=_PNG,
                                      evidence='the logo is missing')]}))])
        out, _ = self.review(work=[_A, _PNG], ask='a backup')
        ident = out['target']
        marked = list(out['unmarked'])
        self.mark_all(out)
        self.s.write(_A_TEXT.replace('7 copies', 'the 7 newest copies'), _A)
        state.write_bytes(os.path.join(self.s.project, *_PNG.split('/')),
                          _PNG_BYTES + b'\x02')
        self.s.fake.plan([
            dict(scenario.fix_check({one: 'fixed' for one in marked})),
            {'when': [BREAK], 'answer': {'findings': [
                dict(finding('Major', None, None, file=_PNG,
                             evidence='the button is gone'),
                     item='correct.wrong')]}}])
        out, _ = self.review(ident)
        self.assertEqual(out['state'], 'passed')
        self.assertEqual(out['late_finds'], 1)

    def test_two_reviews_at_once_lose_no_index_entry(self):
        """Harm: an open review never queued for a written file (V6)."""
        state.ensure_state_root(self.s.project)
        ids = [f'r{number}' for number in range(30)]
        threads = [threading.Thread(
            target=store_lib._update_index,  # pylint: disable=protected-access
            args=(self.s.project, ident, [_A], True)) for ident in ids]
        for one in threads:
            one.start()
        for one in threads:
            one.join()
        self.assertEqual(sorted(store_lib.open_ids(self.s.project, _A)),
                         sorted(ids))

    def test_kind_any_with_no_request_does_not_judge_asked(self):
        """Harm: work failed against a request nobody gave (V10)."""
        self.s.fake.plan([_clean('quick')])
        out, _ = self.review(work=[_A], level='light', transcript=None)
        card = json.loads(self.s.fake.calls()[0]['prompt'])
        self.assertNotIn('quick.asked',
                         [item['id'] for item in card['checklist']])
        cycle = store_lib.Store(self.s.project, out['target']).latest()
        self.assertEqual(cycle['verdicts']['quick.asked'], 'not_judged')
        self.assertIn('quick.asked not judged: no request from the person',
                      out['warnings'])
        self.s.fake.plan([_clean('correct')])
        out, _ = self.review(work=[_B], level='medium', transcript=None)
        cycle = store_lib.Store(self.s.project, out['target']).latest()
        self.assertEqual({item: verdict for item, verdict in
                          cycle['verdicts'].items()
                          if item.startswith('asked.')},
                         {'asked.need': 'not_judged',
                          'asked.ruled-out': 'not_judged',
                          'asked.scope': 'not_judged'})
        self.assertNotIn('against the asked checklist',
                         json.dumps(self.s.fake.calls()))
        self.assertIn('asked not judged: no request from the person',
                      out['warnings'])

    def test_a_bad_work_path_is_refused_and_nothing_is_copied(self):
        """Harm: a file outside the project, or a denied one, sent to a
        reviewer (V11)."""
        _user_settings(self.s.home, kinds={'any': {'deny_paths': [
            'docs/b.md']}})
        outside = os.path.join(os.path.dirname(self.s.project), 'x.md')
        state.write_text(outside, 'outside\n')
        for given in (['docs/missing.md'], ['../x.md'], [outside], [_B]):
            with self.assertRaises(controller.ReviewError):
                self.review(work=given, ask='x')
        code = cli.main(['review', '--work', outside],
                        {constants.PROJECT_DIR_ENV: self.s.project})
        self.assertEqual(code, constants.EXIT_ERROR)
        self.assertEqual(self.s.fake.calls(), [])
        self.assertFalse(os.path.isdir(os.path.join(
            state.state_root(self.s.project), 'targets')))

    def test_a_write_to_a_work_file_queues_its_open_review(self):
        """Harm: a changed file of an open review never reviewed (V12)."""
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'It keeps 7 copies.', 4,
                                      file=_A)]}))])
        out, _ = self.review(work=[_A, _B], ask='a backup')
        hook_queue.main(json.dumps({
            'tool_name': 'Edit', 'cwd': self.s.project,
            'tool_input': {'file_path': os.path.join(self.s.project, _B)}}),
            {})
        self.assertEqual(queue.targets(self.s.project), [out['target']])

    def test_why_is_cut_and_more_than_ten_checks_are_refused(self):
        """Harm: a long --why filling the log; a round too big to start
        (V14)."""
        self.s.fake.plan([_clean('asked'), _clean('correct'), _clean('own')])
        out, _ = self.review(work=[_A], ask='a backup', why='w' * 300,
                             checks=['Is it right?'])
        cycle = store_lib.Store(self.s.project, out['target']).latest()
        self.assertEqual(len(cycle['why']), 200)
        with self.assertRaises(controller.ReviewError) as caught:
            self.review(work=[_B], ask='a backup',
                        checks=[f'Check {n}?' for n in range(11)])
        self.assertIn('at most 10 --check lines', str(caught.exception))


class LayersAndReportTest(unittest.TestCase):
    """V9, V13, V15."""

    def setUp(self):
        self.s = scenario.Scenario(self)

    def test_a_miss_in_one_project_is_not_counted_in_another(self):
        """Harm: one project's miss blamed on another's review (V9)."""
        for project in ('/one', '/two'):
            log.append('cycle_end', project=project, id='plan', cycle=1,
                       level='light', state='passed', paths=['plan.md'])
        log.append('cycle_end', project='/one', id='later', cycle=1,
                   level='medium', state='passed', paths=['plan.md'],
                   missed_from=[{'id': 'plan', 'cycle': 1,
                                 'level': 'light'}])
        numbers = weekly.measures(log.read(1), 14)
        self.assertEqual(numbers['levels']['light']['missed'], 1)

    def test_a_project_cannot_lower_the_default_level(self):
        """Harm: a project making every review light (V13)."""
        folder = os.path.join(self.s.project, '.claude', 'fresheyes')
        state.write_json(os.path.join(folder, 'settings.json'), {
            'default_level': 'light',
            'kinds': {'requirements': {'default_level': 'light'},
                      'any': {'default_level': 'strong'}}})
        settings = settings_lib.load(self.s.project)
        every = kinds.kinds(settings)
        self.assertEqual((settings['default_level'],
                          every['requirements']['default_level'],
                          every['any']['default_level']),
                         ('medium', 'medium', 'strong'))
        ignored = ' | '.join(kinds.ignored_settings(settings))
        self.assertIn('project: default_level', ignored)
        self.assertIn('kinds.requirements.default_level', ignored)

    def test_a_second_report_is_written_once_the_days_have_passed(self):
        """Harm: one report, then never another (V15)."""
        settings = settings_lib.load(self.s.project)
        old = (datetime_today() - weekly.datetime.timedelta(days=8))
        state.write_text(os.path.join(weekly.reports_dir(),
                                      f'{old.isoformat()}.md'), 'old\n')
        log.append('ask', project=self.s.project, session='s', words=['x'])
        raw = json.dumps({'source': 'startup', 'cwd': self.s.project})
        hook_session_start.main({}, raw)
        hook_session_start.main({}, raw)
        self.assertEqual(weekly.newest(), datetime_today())
        self.assertEqual(len(os.listdir(weekly.reports_dir())), 2)
        self.assertFalse(weekly.due(settings))


def datetime_today():
    """Returns today's date."""
    return weekly.datetime.date.today()


if __name__ == '__main__':
    unittest.main()
