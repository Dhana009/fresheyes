"""Phase 3: decisions, the fixer, fix checks, the break check, the cap."""

import json
import os
import unittest

import scenario
from scenario import (finding, clean, step, discovery, fixer, fix_check,
                      break_check, mark_all, round_one_two_findings, FIXED,
                      TARGET, STORE, QUICK)
import support  # noqa: F401  pylint: disable=unused-import
from fresheyes import cards
from fresheyes import constants
from fresheyes import controller

ONE = 'c1-r1-ears-1'
TWO = 'c1-r1-ears-2'


def _fixing(test, **settings):
    """Returns a scenario whose cycle 1 is in fixing with ONE and TWO."""
    s = scenario.Scenario(test, **settings)
    s.fake.plan(round_one_two_findings())
    out, _ = s.review()
    test.assertEqual(out['unmarked'], [ONE, TWO])
    return s


def _status(s):
    return {f['id']: f['status'] for f in s.findings()}


class RoundsTest(unittest.TestCase):
    """Rounds 2 and 3 check fixes; they never discover again."""

    def test_fresh_fixer_makes_the_fix_and_only_code_writes_it(self):
        """Harm: the writer's session fixing its own work."""
        s = _fixing(self)
        mark_all(s)
        s.fake.plan([fixer(FIXED, [ONE, TWO]),
                     fix_check({ONE: 'fixed', TWO: 'fixed'}), break_check()])
        out, code = s.review()
        self.assertEqual((out['state'], code), ('passed', 0))
        self.assertEqual(s.read(), FIXED)
        call = next(c for c in s.fake.calls() if scenario.FIXER in c['prompt'])
        argv = call['argv']
        self.assertEqual(argv[argv.index('--tools') + 1],
                         'Read,Grep,Glob,Edit')
        self.assertNotEqual(os.path.realpath(call['cwd']), s.project)
        card = json.loads(call['prompt'])
        self.assertEqual(card['touch_only'], [TARGET])
        self.assertEqual([f['id'] for f in card['findings']], [ONE, TWO])
        self.assertEqual(s.store.records()[-1]['ended_by'], 'round_2')
        self.assertIn('fixed it', s.report())

    def test_nothing_runs_while_a_finding_is_unmarked(self):
        """Harm: a fix round started before the author decided."""
        s = _fixing(self)
        controller.decide(s.project, TARGET, ONE, 'fix', cwd=s.project)
        calls = len(s.fake.calls())
        out, code = s.review()
        self.assertEqual((out['state'], out['unmarked'], code),
                         ('fixing', [TWO], constants.EXIT_AUTHOR))
        self.assertEqual(len(s.fake.calls()), calls)

    def test_a_finding_found_fixed_is_not_checked_again(self):
        """Harm: re-reviewing old text every round."""
        s = _fixing(self)
        mark_all(s)
        half = FIXED.replace('2. The system shall respond quickly.',
                             '2. The system shall respond quickly!')
        s.fake.plan([fixer(half), fix_check({ONE: 'fixed', TWO: 'not_fixed'}),
                     break_check()])
        out, _ = s.review()
        self.assertEqual(_status(s), {ONE: 'fixed', TWO: 'open'})
        self.assertEqual((out['state'], out['round']), ('fixing', 2))
        self.assertEqual(s.findings()[1]['failed_repairs'], 1)
        mark_all(s)
        s.fake.plan([fixer(FIXED), fix_check({TWO: 'fixed'}), break_check()])
        out, _ = s.review()
        checked = [card for card in s.cards(scenario.FIX_CHECK)]
        self.assertEqual([f['id'] for f in checked[-1]['findings']], [TWO])
        self.assertEqual(out['state'], 'passed')

    def test_major_on_a_changed_line_blocks_with_its_own_id(self):
        """Harm: the damage a fix did passing unseen."""
        s = _fixing(self)
        mark_all(s)
        broken = finding('Major', 'shall show Saved after storing', 12)
        broken['item'] = 'ears.testable'
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check([broken])])
        out, code = s.review()
        self.assertEqual((out['state'], code), ('fixing', 1))
        self.assertEqual(out['open'], ['c1-r2-break-1'])
        self.assertEqual(out['unmarked'], ['c1-r2-break-1'])
        self.assertEqual(s.store.records()[-1]['change_findings'],
                         ['c1-r2-break-1'])

    def test_break_checker_sees_only_the_changes_not_the_list(self):
        """Harm: a break check that repeats the old list instead of looking
        at what changed."""
        s = _fixing(self)
        mark_all(s)
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check()])
        s.review()
        call = next(c for c in s.fake.calls() if scenario.BREAK in c['prompt'])
        work_files = [f for f in call['files'] if not f.startswith(
            'knowledge/') and f != 'scope.json']
        self.assertEqual(work_files, ['changes.md'])
        card = json.loads(call['prompt'])
        self.assertNotIn('findings', card)
        self.assertNotIn(STORE, call['prompt'])

    def test_late_find_is_one_line_never_blocks_never_carried(self):
        """Harm: moving goalposts: a late find blocking, or carried."""
        s = _fixing(self)
        mark_all(s)
        late = finding('Blocker', 'Save a file and tell the person it saved',
                       5)
        late['item'] = 'intent.need'
        late['asked_quote'] = scenario.ASK
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check([late])])
        out, code = s.review()
        self.assertEqual((out['state'], code), ('passed', 0))
        self.assertEqual(out['late_finds'], 1)
        self.assertIn('a late find of Blocker severity', out['warnings'][0])
        self.assertEqual(s.report().count('c1-r2-late-1'), 2)
        self.assertNotIn('c1-r2-late-1', [f['id'] for f in s.findings()])

    def test_a_cycle_after_one_that_did_not_pass_starts_with_full_discovery(
            self):
        """Harm: moving goalposts: a new cycle judged only on changes, with
        the old cycle's finds carried in."""
        s = _fixing(self)
        controller.rule(s.project, TARGET, ONE, 'overrule')
        s.fake.plan([])
        mark_all(s, 'contest', 'not a problem')
        s.review()
        controller.rule(s.project, TARGET, 'cycle', 'close')
        self.assertEqual(s.cycle()['state'], 'closed_unresolved')
        s.write(FIXED)
        s.fake.plan([clean('intent'), step('ears', discovery({}))])
        out, _ = s.review()
        cycle = s.cycle()
        self.assertEqual((out['cycle'], cycle['changed_lines']), (2, None))
        self.assertEqual(cycle['late'], [])

    def test_fixer_edit_to_another_file_is_refused_and_review_goes_on(self):
        """Harm: a fixer writing outside its copy; a cycle left with no next
        state."""
        s = _fixing(self)
        mark_all(s)
        s.fake.plan([dict(fixer(FIXED), write={TARGET: FIXED,
                                               'notes.md': 'mine'})])
        out, code = s.review()
        self.assertEqual((out['state'], code), ('incomplete', 1))
        self.assertEqual(s.read(), scenario.WORK)
        self.assertIn('changed files other than its copy (notes.md)',
                      s.report())
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check()])
        out, _ = s.review()
        self.assertEqual(out['state'], 'passed')

    def test_target_moved_while_the_fixer_ran_is_not_overwritten(self):
        """Harm: the author's edit lost under the fixer's copy."""
        s = _fixing(self)
        mark_all(s)
        mine = scenario.WORK + '\nThe author was here.\n'
        path = os.path.join(s.project, *TARGET.split('/'))
        s.fake.plan([dict(fixer(FIXED), write={TARGET: FIXED, path: mine})])
        out, _ = s.review()
        self.assertEqual(out['state'], 'incomplete')
        self.assertEqual(s.read(), mine)
        self.assertIn('the target changed while the fixer ran', s.report())

    def test_author_change_that_is_no_fix_ends_the_cycle_rewritten(self):
        """Harm: new work judged only by the break checker."""
        s = _fixing(self)
        s.write(scenario.WORK + '3. The system shall print it.\n')
        s.fake.plan([clean('intent'), step('ears', discovery({}))])
        out, _ = s.review()
        self.assertEqual(s.store.read_cycle(1)['state'], 'rewritten')
        self.assertEqual((out['cycle'], out['state']), (2, 'passed'))
        self.assertEqual(len(s.cards('the ears checklist')), 2)

    def test_author_change_between_rounds_ends_the_cycle_rewritten(self):
        """Harm: new work slipped in between rounds."""
        s = _fixing(self)
        mark_all(s)
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'not_fixed'}),
                     break_check()])
        s.review()
        s.write(FIXED + 'More.\n')
        s.fake.plan([clean('intent'), step('ears', discovery({}))])
        out, _ = s.review()
        self.assertEqual(s.store.read_cycle(1)['ended_by'], 'rewritten')
        self.assertEqual(out['cycle'], 2)

    def test_author_fixer_may_change_lines_near_a_marked_finding(self):
        """Harm: with fixer author, every fix read as a rewrite."""
        s = _fixing(self, fixer='author')
        mark_all(s)
        s.write(FIXED)
        s.fake.plan([fix_check({ONE: 'fixed', TWO: 'fixed'}), break_check()])
        out, _ = s.review()
        self.assertEqual(out['state'], 'passed')
        self.assertEqual([c for c in s.fake.calls()
                          if scenario.FIXER in c['prompt']], [])

    def test_round_three_without_a_pass_goes_to_the_person(self):
        """Harm: endless rounds."""
        s = _fixing(self)
        for _ in range(2):
            mark_all(s)
            s.fake.plan([fixer(FIXED + 'x\n' * len(s.fake.calls())),
                         fix_check({ONE: 'not_fixed', TWO: 'not_fixed'}),
                         break_check(), {'when': ['cause'], 'answer': {
                             'finding': ONE, 'assumption': 'a',
                             'evidence': 'b'}, 'repeat': True}])
            out, code = s.review()
        self.assertEqual((out['state'], out['round'], out['waiting_for'],
                          code), ('waiting_for_person', 3, 'round_cap', 3))
        calls = len(s.fake.calls())
        s.review()
        self.assertEqual(len(s.fake.calls()), calls)

    def test_a_cycle_left_with_only_contests_goes_to_the_person(self):
        """Harm: a contest won by default."""
        s = _fixing(self)
        mark_all(s, 'contest', 'line 9 is one response')
        out, code = s.review()
        self.assertEqual((out['state'], out['waiting_for'], code),
                         ('waiting_for_person', 'contests', 3))

    def test_contest_needs_evidence(self):
        """Harm: a contest the person cannot judge."""
        s = _fixing(self)
        with self.assertRaises(controller.ReviewError):
            controller.decide(s.project, TARGET, ONE, 'contest', None,
                              cwd=s.project)

    def test_rewrite_ends_the_cycle_and_a_second_without_a_pass_asks(self):
        """Harm: rewriting to escape the round cap."""
        s = _fixing(self)
        for number in (1, 2):
            mark_all(s)
            s.fake.plan([fixer(s.read() + f'n{number}\n'),
                         fix_check({f['id']: 'not_fixed'
                                    for f in s.findings()}),
                         break_check()])
            s.review()
            self.assertTrue(s.cycle()['reached_checking'])
            s.write(f'# Rewrite {number}\n\n## Request\n\nSave.\n\n1. '
                    + STORE + '.\n2. It shall ' + QUICK + '.\n')
            s.fake.plan(round_one_two_findings() if number == 1 else [])
            out, code = s.review()
        self.assertEqual((out['cycle'], out['state'], out['waiting_for'],
                          code), (3, 'waiting_for_person', 'cycle_cap', 3))
        controller.rule(s.project, TARGET, 'cycle', 'new_cycle')
        s.fake.plan([clean('intent'), step('ears', discovery({}))])
        out, _ = s.review()
        self.assertEqual((out['cycle'], out['state']), (3, 'passed'))

    def test_fixer_copy_over_budget_is_discarded_then_more_room(self):
        """Harm: fixes adding new ground; a fix that needs room with no way
        out."""
        s = _fixing(self)
        mark_all(s)
        long = scenario.WORK + 'x\n' * 9
        for _ in range(2):
            s.fake.plan([fixer(long)])
            out, _ = s.review()
        self.assertEqual(s.read(), scenario.WORK)
        self.assertEqual((out['state'], out['waiting_for']),
                         ('waiting_for_person', 'fixer_budget'))
        self.assertEqual(s.cards(scenario.FIXER)[-1]['stop']['max_lines'],
                         {TARGET: 16})
        controller.rule(s.project, TARGET, 'cycle', 'more_room')
        s.fake.plan([fixer(long), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check()])
        out, _ = s.review()
        self.assertEqual(s.cards(scenario.FIXER)[-1]['stop']['max_lines'],
                         {TARGET: 32})
        self.assertEqual(out['state'], 'passed')

    def test_a_ten_line_copy_has_at_least_five_lines_of_room(self):
        """Harm: a budget of zero lines for a small work."""
        settings = {'fixer_growth': 0.1}
        self.assertEqual(cards.fixer_budget(10, settings, 0), 15)
        self.assertEqual(cards.fixer_budget(100, settings, 0), 110)
        self.assertEqual(cards.fixer_budget(10, settings, 1), 30)

    def test_more_room_doubles_the_whole_max_lines(self):
        """Harm: a more_room ruling that adds only a few lines, so a fix
        that needs room still has no way out."""
        settings = {'fixer_growth': 0.1}
        self.assertEqual(cards.fixer_budget(100, settings, 0), 110)
        self.assertEqual(cards.fixer_budget(100, settings, 1), 220)
        self.assertEqual(cards.fixer_budget(100, settings, 2), 440)

    def test_fixer_that_replaces_most_lines_ends_the_cycle_rewritten(self):
        """Harm: a fixer that rewrites the whole work passing on fix checks
        alone, its new text never discovered."""
        s = _fixing(self)
        mark_all(s)
        other = ''.join(f'Line {n} of a new text.\n' for n in range(1, 12))
        s.fake.plan([fixer(other, [ONE, TWO]),
                     fix_check({ONE: 'fixed', TWO: 'fixed'}), break_check(),
                     clean('intent'), step('ears', discovery({}))])
        out, _ = s.review()
        self.assertEqual(s.read(), other)
        self.assertEqual(s.store.read_cycle(1)['ended_by'], 'rewritten')
        self.assertEqual(out['cycle'], 2)
        self.assertEqual(s.cards(scenario.FIX_CHECK), [])
        self.assertEqual(len(s.cards('the ears checklist')), 2)

    def test_retried_fixer_starts_from_the_work_not_the_failed_try(self):
        """Harm: a failed try's half-edit written to the target by the next
        try."""
        s = _fixing(self, retries=1)
        mark_all(s)
        s.fake.plan([dict(fixer('HALF-EDITED\n'), exit=1),
                     dict(fixer('', [ONE, TWO]), write={},
                          append={TARGET: 'x\n'}),
                     fix_check({ONE: 'fixed', TWO: 'fixed'}), break_check()])
        out, _ = s.review()
        self.assertEqual(s.read(), scenario.WORK + 'x\n')
        self.assertEqual(out['state'], 'passed')

    def test_late_blocker_warning_leads_the_chat_line_and_report(self):
        """Harm: a late Blocker passed in silence, its warning buried below
        the state."""
        s = _fixing(self)
        mark_all(s)
        late = finding('Blocker', 'Save a file and tell the person it saved',
                       5)
        late['item'] = 'intent.need'
        late['asked_quote'] = scenario.ASK
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check([late])])
        out, _ = s.review()
        self.assertTrue(out['line'].startswith(
            'fresheyes: WARNING: a late find of Blocker severity'), out['line'])
        body = s.report().split('\n', 2)[2]
        self.assertTrue(body.startswith(
            '**Warning:** a late find of Blocker severity'), body[:200])

    def test_late_find_is_not_carried_into_the_next_cycle(self):
        """Harm: moving goalposts: a late find from one cycle blocking or
        warning in the next."""
        s = _fixing(self)
        mark_all(s)
        late = finding('Blocker', 'Save a file and tell the person it saved',
                       5)
        late['item'] = 'intent.need'
        late['asked_quote'] = scenario.ASK
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check([late])])
        out, _ = s.review()
        self.assertEqual((out['state'], out['late_finds']), ('passed', 1))
        s.write(FIXED + '4. The system shall log each save.\n')
        s.fake.plan([clean('intent'), step('ears', discovery({}))])
        out, code = s.review()
        self.assertEqual((out['cycle'], out['state'], code), (2, 'passed', 0))
        self.assertEqual((out['late_finds'], out['warnings']), (0, []))
        self.assertEqual(s.cycle()['late'], [])
        self.assertNotIn('c1-r2-late-1', s.report())
        self.assertNotIn('c1-r2-late-1', [f['id'] for f in s.findings()])

    def test_fix_checks_are_grouped_within_max_runs(self):
        """Harm: a round starting more processes than max_runs."""
        s = scenario.Scenario(self, max_runs=3)
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.one-thing': [finding('Major', STORE, 9)],
            'ears.testable': [finding('Major', QUICK, 11)],
            'ears.shall': [finding('Major', 'Check: open the file', 10)]}))])
        s.review()
        mark_all(s)
        ids = [f['id'] for f in s.findings()]
        s.fake.plan([fixer(FIXED), fix_check({i: 'fixed' for i in ids}),
                     break_check()])
        s.review()
        checks = s.cards(scenario.FIX_CHECK)
        self.assertEqual(len(checks), 2)
        self.assertEqual(sorted(f['id'] for c in checks
                                for f in c['findings']), sorted(ids))


if __name__ == '__main__':
    unittest.main()
