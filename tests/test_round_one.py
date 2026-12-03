"""Phase 2: round 1, discovery, check and merge, the list, incomplete."""

import os
import unittest

import scenario
from scenario import finding, discovery, step, clean
import support  # noqa: F401  pylint: disable=unused-import
from fresheyes import constants
from fresheyes import controller

_STORE = 'shall store the file and show Saved'


class RoundOneTest(unittest.TestCase):
    """Round 1 finds once, checks every finding in code, and merges."""

    def test_unknown_item_or_quote_not_in_work_is_dropped(self):
        """Harm: invented findings frozen into the list."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.one-thing': [finding('Major', _STORE, 9)],
            'ears.invented': [finding('Major', _STORE, 9)],
            'ears.testable': [finding('Major', 'shall answer in 2 seconds',
                                      11)]}))])
        out, code = s.review()
        self.assertEqual(code, constants.EXIT_AUTHOR)
        items = [f['item'] for f in s.findings()]
        self.assertEqual(items, ['ears.one-thing'])
        self.assertEqual(out['open'], ['c1-r1-ears-1'])
        self.assertIn('not in the pass bar', s.report())
        self.assertIn('its quote is not in the work', s.report())

    def test_quote_matches_across_white_space_and_gets_its_real_line(self):
        """Harm: a real finding dropped for a line break, or pointing at the
        wrong line."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.one-thing': [finding('Major', 'show   Saved.\n Check:',
                                       2)]}))])
        s.review()
        self.assertEqual(s.findings()[0]['location']['line'], 9)

    def test_absence_whose_words_are_present_is_dropped(self):
        """Harm: a false "missing" finding."""
        s = scenario.Scenario(self)
        present = {'words': ['Check:'], 'after_line': 9,
                   'what': 'no check under line 9'}
        missing = {'words': ['within 2 seconds'], 'after_line': 11,
                   'what': 'no number under line 11'}
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.testable': [finding('Major', None, 9, present),
                              finding('Major', None, 11, missing)]}))])
        s.review()
        self.assertEqual([f['absence']['after_line'] for f in s.findings()],
                         [11])
        self.assertIn('the words it says are missing are there', s.report())

    def test_duplicates_from_two_runs_merge_with_the_highest_severity(self):
        """Harm: one problem on the list twice and fixed twice."""
        rows = {'medium': {'perspectives': ['intent', 'ears'], 'runs': 2}}
        s = scenario.Scenario(self, kinds={'requirements': {'levels': rows}})
        s.fake.plan([clean('intent'), clean('intent'),
                     step('ears', discovery({'ears.one-thing': [
                         finding('Major', _STORE, 9, evidence='major one')]})),
                     step('ears', discovery({'ears.one-thing': [
                         finding('Blocker', 'The system ' + _STORE, 9,
                                 evidence='blocker one')]}))])
        s.review()
        merged = s.findings()
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]['severity'], 'Blocker')
        self.assertEqual(merged[0]['evidence'], 'blocker one')
        self.assertEqual(merged[0]['found_by'], 2)

    def test_process_over_max_findings_keeps_most_severe_and_says_so(self):
        """Harm: findings silently lost past the limit."""
        s = scenario.Scenario(self, max_findings=2)
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.no-vague': [finding('Nit', 'respond quickly', 11)],
            'ears.one-thing': [finding('Major', _STORE, 9)],
            'ears.testable': [finding('Blocker', 'respond quickly', 11)]}))])
        s.review()
        self.assertEqual(sorted(f['severity'] for f in s.findings()),
                         ['Blocker', 'Major'])
        self.assertIn('reported 3 findings; kept its 2 most severe '
                      '(max_findings)', s.report())

    def test_ids_by_severity_then_line_and_a_nit_is_noted(self):
        """Harm: ids that move between runs, or a Nit blocking the work."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.one-thing': [finding('Major', _STORE, 9)],
            'ears.testable': [finding('Blocker', 'respond quickly', 11)],
            'ears.no-vague': [finding('Nit', 'quickly', 11)]}))])
        out, _ = s.review()
        listed = {f['id']: (f['severity'], f['status']) for f in s.findings()}
        self.assertEqual(listed, {'c1-r1-ears-1': ('Blocker', 'open'),
                                  'c1-r1-ears-2': ('Major', 'open'),
                                  'c1-r1-ears-note-1': ('Nit', 'noted')})
        self.assertEqual(out['unmarked'], ['c1-r1-ears-1', 'c1-r1-ears-2'])
        self.assertEqual(out['state'], 'fixing')

    def test_no_blocking_finding_passes_in_round_one(self):
        """Harm: a clean work held for rounds it does not need."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.no-vague': [finding('Nit', 'quickly', 11)]}))])
        out, code = s.review()
        self.assertEqual((out['state'], code), ('passed', 0))
        self.assertEqual(s.store.records()[-1]['ended_by'], 'round_1')
        again, code = s.review()
        self.assertEqual((again['state'], code), ('passed', 0))
        self.assertEqual(len(s.fake.calls()), 2)

    def test_incomplete_round_reruns_and_a_second_goes_to_the_person(self):
        """Harm: a cycle stuck for ever on failing reviewers."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), {'when': ['the ears checklist'],
                                       'exit': 1, 'repeat': True}])
        out, code = s.review()
        self.assertEqual((out['state'], out['round'], code),
                         ('incomplete', 1, constants.EXIT_AUTHOR))
        self.assertEqual(s.findings(), [])
        s.fake.plan([clean('intent'), {'when': ['the ears checklist'],
                                       'exit': 1, 'repeat': True}])
        out, code = s.review()
        self.assertEqual((out['state'], out['round'], out['waiting_for'],
                          code), ('waiting_for_person', 1,
                                  'reviewers_failed', constants.EXIT_PERSON))
        calls = len(s.fake.calls())
        out, code = s.review()
        self.assertEqual(code, constants.EXIT_PERSON)
        self.assertEqual(len(s.fake.calls()), calls)

    def test_incomplete_round_then_success_keeps_round_one(self):
        """Harm: a rerun counted as a new round."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), {'when': ['the ears checklist'],
                                       'exit': 1}])
        s.review()
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.one-thing': [finding('Major', _STORE, 9)]}))])
        out, _ = s.review()
        self.assertEqual((out['state'], out['round'], out['open']),
                         ('fixing', 1, ['c1-r1-ears-1']))

    def test_request_file_is_on_every_card_and_first_in_the_report(self):
        """Harm: a work judged against a request nobody sees."""
        s = scenario.Scenario(self, chat=None)
        s.write('Store files for ever.\n', 'request.md')
        s.fake.plan([clean('intent'), clean('ears')])
        out, _ = s.review(request='request.md')
        for card in s.cards('"goal"'):
            self.assertEqual(card['their_words'],
                             {'source': 'request.md',
                              'text': 'Store files for ever.\n'})
        text = s.report()
        self.assertLess(text.index('Store files for ever.'),
                        text.index('## State'))
        self.assertTrue(out['line'].startswith(
            'fresheyes: request: request.md'))
        self.assertEqual(s.store.read_file(1, 'request.md'),
                         'Store files for ever.\n')

    def test_request_section_is_used_without_a_request_file(self):
        """Harm: a work's own request ignored."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), clean('ears')])
        s.review()
        cards = s.cards('"goal"')
        self.assertEqual(len(cards), 2)
        for card in cards:
            self.assertEqual(card['their_words']['text'],
                             'Save a file and tell the person it saved.')

    def test_without_any_request_intent_is_not_judged(self):
        """Harm: intent judged against nothing, passed in silence."""
        s = scenario.Scenario(self, work='# R\n\n1. It shall save.\n',
                              chat=None)
        s.fake.plan([clean('ears')])
        out, code = s.review()
        self.assertEqual(s.cards('the intent checklist'), [])
        self.assertEqual(s.cycle()['verdicts']['intent.need'], 'not_judged')
        self.assertEqual((out['state'], code), ('passed', 0))
        self.assertIn('intent not judged', out['warnings'][0])
        self.assertTrue(out['line'].startswith('fresheyes: WARNING'))
        self.assertTrue(s.report().split('\n')[2].startswith('**Warning:**'))

    def test_review_is_refused_until_the_self_check_passed(self):
        """Harm: reviews run by a reviewer that may see the author's chat."""
        s = scenario.Scenario(self)
        os.remove(os.path.join(s.home, '.claude', 'fresheyes',
                               'isolation.json'))
        s.fake.plan([{'leak': True}])
        with self.assertRaises(controller.ReviewError) as caught:
            s.review()
        self.assertIn('self-check has not passed', str(caught.exception))

    def test_unknown_kind_is_an_error(self):
        """Harm: a file reviewed by a kind it is not."""
        s = scenario.Scenario(self)
        s.write('x\n', 'notes.md')
        with self.assertRaises(controller.ReviewError):
            controller.review(s.project, 'notes.md', cwd=s.project)

    def test_round_one_never_starts_more_than_max_runs(self):
        """Harm: a round that silently starts more processes than allowed."""
        s = scenario.Scenario(self, max_runs=1)
        with self.assertRaises(controller.ReviewError) as caught:
            s.review()
        self.assertIn('max_runs', str(caught.exception))
        self.assertEqual(s.fake.calls(), [])

    def test_bin_review_prints_one_object_and_exits_by_state(self):
        """Harm: a caller unable to read the result."""
        import json  # pylint: disable=import-outside-toplevel
        import subprocess  # pylint: disable=import-outside-toplevel
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.one-thing': [finding('Major', _STORE, 9)]}))])
        done = subprocess.run([support.BIN, 'review', scenario.TARGET],
                              cwd=s.project, text=True, capture_output=True,
                              check=False, env=dict(os.environ))
        self.assertEqual(done.returncode, 1, done.stdout)
        data = json.loads(done.stdout)
        self.assertEqual(data['open'], ['c1-r1-ears-1'])
        self.assertTrue(data['report'].endswith('cycle-1/report.md'))


if __name__ == '__main__':
    unittest.main()
