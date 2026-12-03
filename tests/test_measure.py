"""v0.2 phase 3: the log's cycle lines, cost, missed_from, worth, the report,
the weekly notice and status --stats."""

import datetime
import json
import os
import unittest

import scenario
from scenario import discovery, finding, step
import support  # noqa: F401  pylint: disable=unused-import
from fresheyes import cli
from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_prompt
from fresheyes import hook_session_start
from fresheyes import log
from fresheyes import notices
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import weekly

_FILE = 'tools/backup.sh'
_TEXT = '#!/bin/sh\npg_dump app > /backups/app.sql\nrm -rf /backups/*\n'
_FIELDS = ('at', 'event', 'project', 'id', 'cycle', 'kind', 'level',
           'level_by', 'level_asked', 'why', 'started_by', 'after_ask',
           'files', 'text_lines', 'rounds', 'ended_by', 'found',
           'round1_blocking', 'fixed', 'contested', 'upheld', 'overruled',
           'late_finds', 'processes', 'seconds', 'cost_usd', 'missed_from')


def _clean(perspective, cost=None):
    """Returns a repeating plan step with no findings."""
    one = dict(scenario.clean(perspective), repeat=True)
    if cost is not None:
        one['cost'] = cost
    return one


def _ends():
    """Returns the log's cycle_end lines."""
    return [one for one in log.read(1) if one['event'] == 'cycle_end']


class LogTest(unittest.TestCase):
    """Every finished cycle leaves one line; the numbers in it."""

    def setUp(self):
        self.s = scenario.Scenario(self, work='# unused\n')
        self.s.write(_TEXT, _FILE)

    def review(self, target=None, **options):
        """Runs review in the --work form."""
        transcript = options.pop('transcript', self.s.transcript)
        return controller.review(self.s.project, target, None,
                                 cwd=self.s.project, options=options,
                                 transcript=transcript)

    def test_each_cycle_end_writes_one_line_with_every_field(self):
        """Harm: nothing to measure."""
        self.s.fake.plan([_clean('asked'), _clean('correct')])
        out, _ = self.review(work=[_FILE], ask='a backup', level='medium',
                             why='other teams rely on it')
        self.review(out['target'])
        ends = _ends()
        self.assertEqual(len(ends), 1)
        line = ends[0]
        for key in _FIELDS:
            self.assertIn(key, line)
        self.assertEqual(
            (line['id'], line['cycle'], line['level'], line['level_by'],
             line['why'], line['started_by'], line['files'],
             line['ended_by'], line['processes'], line['missed_from']),
            (out['target'], 1, 'medium', 'agent', 'other teams rely on it',
             'request', 1, 'round_1', 2, []))
        self.assertEqual(line['found'], {'Blocker': 0, 'Major': 0, 'Nit': 0})

    def test_cost_sums_each_processes_total_cost(self):
        """Harm: what a review costs unknown."""
        self.s.fake.plan([_clean('asked', 0.25), _clean('correct', 0.5)])
        self.review(work=[_FILE], ask='a backup')
        self.assertEqual((_ends()[0]['cost_usd'], _ends()[0]['cost_missing']),
                         (0.75, 0))

    def test_a_reply_without_a_cost_makes_the_cost_null(self):
        """Harm: a cost that looks complete but is not (V2)."""
        self.s.fake.plan([_clean('asked', 0.25), _clean('correct')])
        self.review(work=[_FILE], ask='a backup')
        self.assertEqual((_ends()[0]['cost_usd'], _ends()[0]['cost_missing']),
                         (None, 1))

    def test_a_later_major_on_an_unchanged_line_records_missed_from(self):
        """Harm: misses of an earlier review invisible."""
        self.s.fake.plan([_clean('quick')])
        first, _ = self.review(work=[_FILE], ask='a backup', level='light',
                               name='first')
        self.assertEqual(first['state'], 'passed')
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'rm -rf /backups/*', 3,
                                      file=_FILE)]}))])
        self.review(work=[_FILE], ask='a backup', name='second')
        controller.rule(self.s.project, 'second', 'c1-r1-correct-1',
                        'overrule')
        self.review('second')
        second = [one for one in _ends() if one['id'] == 'second'][0]
        self.assertEqual(second['missed_from'],
                         [{'id': 'first', 'cycle': 1, 'level': 'light'}])

    def test_a_changed_line_does_not_count_as_missed(self):
        """Harm: the earlier review blamed for new text."""
        self.s.fake.plan([_clean('quick')])
        self.review(work=[_FILE], ask='a backup', level='light', name='first')
        self.s.write(_TEXT.replace('rm -rf /backups/*', 'rm -rf /backups/'),
                     _FILE)
        self.s.fake.plan([_clean('asked'), step('correct', discovery({
            'correct.wrong': [finding('Major', 'rm -rf /backups/', 3,
                                      file=_FILE)]}))])
        self.review(work=[_FILE], ask='a backup', name='second')
        controller.rule(self.s.project, 'second', 'c1-r1-correct-1',
                        'overrule')
        self.review('second')
        second = [one for one in _ends() if one['id'] == 'second'][0]
        self.assertEqual(second['missed_from'], [])

    def test_why_with_a_key_in_it_is_masked(self):
        """Harm: a secret written into the log."""
        self.s.fake.plan([_clean('asked'), _clean('correct')])
        self.review(work=[_FILE], ask='a backup',
                    why='uses api_key=abcd1234efgh for the store')
        why = _ends()[0]['why']
        self.assertNotIn('abcd1234efgh', why)
        self.assertIn('[masked]', why)

    def test_worth_typed_by_the_person_is_logged_and_from_bash_is_not(self):
        """Harm: worth answers forged by the agent."""
        self.s.fake.plan([_clean('asked'), _clean('correct')])
        out, _ = self.review(work=[_FILE], ask='a backup', name='bk')
        self.assertIn('fresheyes worth bk yes|too_much|too_little',
                      out['line'])
        raw = json.dumps({'prompt': 'fresheyes worth bk too_much',
                          'cwd': self.s.project, 'session_id': 's1'})
        text, _ = hook_prompt.main(raw, {})
        self.assertIn('worth recorded: too_much for bk', text)
        code = cli.main(['worth', 'bk', 'yes'],
                        {constants.PROJECT_DIR_ENV: self.s.project})
        self.assertEqual(code, constants.EXIT_ERROR)
        worth = [one for one in log.read(1) if one['event'] == 'worth']
        self.assertEqual([(one['id'], one['cycle'], one['answer'])
                          for one in worth], [('bk', 1, 'too_much')])

    def test_status_stats_has_this_weeks_counts(self):
        """Harm: the counts only in a file nobody opens."""
        self.s.fake.plan([_clean('asked'), _clean('correct')])
        self.review(work=[_FILE], ask='a backup')
        stats = controller.stats(self.s.project)
        self.assertEqual((stats['week']['totals']['reviews'],
                          stats['week']['levels']['medium']['reviews']),
                         (1, 1))


class ReportTest(unittest.TestCase):
    """The report and its weekly notice."""

    def setUp(self):
        self.s = scenario.Scenario(self)
        self.settings = settings_lib.load(self.s.project)

    def test_a_rule_above_its_value_trips_with_its_then_text(self):
        """Harm: a number printed with no action."""
        for blocking in (0, 0, 1):
            log.append('cycle_end', project='/p', id='x', cycle=1,
                       level='strong', level_by='agent', state='passed',
                       round1_blocking=blocking, found={'Major': blocking},
                       paths=['a.md'], cost_usd=0.5, processes=7,
                       overruled=0, fixed=blocking, waits=[])
        text = state.read_text(weekly.write(self.settings))
        self.assertIn("* over_picked_share.strong: 0.667 (rule: above 0.6) "
                      "\u26a0 lower strong's runs, or tighten `level_rules`",
                      text)
        self.assertIn('* missed_count.light: no data', text)
        self.assertIn('missed of', text)
        self.assertIn('never looked at again', text)
        self.assertIn('missed counts only problems a later fresheyes review '
                      'found. Before lowering a level', text)

    def test_session_start_writes_the_report_once_per_period(self):
        """Harm: no report, or one at every session start."""
        raw = json.dumps({'source': 'startup', 'cwd': self.s.project})
        hook_session_start.main({}, raw)
        self.assertIsNone(weekly.newest())
        log.append('ask', project=self.s.project, session='s', words=['x'])
        hook_session_start.main({}, raw)
        hook_session_start.main({}, raw)
        self.assertEqual(weekly.newest(), datetime.date.today())
        ready = [one for one in notices.read()
                 if one['title'] == 'fresheyes weekly report ready']
        self.assertEqual(len(ready), 1)
        self.assertEqual(ready[0]['level'], 'info')
        self.assertTrue(os.path.isfile(ready[0]['body']))


if __name__ == '__main__':
    unittest.main()
