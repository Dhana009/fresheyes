"""The v0.5 pilot: causes, fixing by cause, recheck after hand fixes.

Every test here runs with pilot_causes true (the default on this branch);
the v0.4.1 tests run with it false (support.FakeModel.use).
"""

import json
import os
import unittest

import scenario
from scenario import (finding, clean, step, discovery, mark_all, TARGET,
                      STORE, QUICK, WORK)
import support  # noqa: F401  pylint: disable=unused-import
from fresheyes import causes
from fresheyes import controller
from fresheyes import files

# Round 1 ranks the most severe first: the Blocker on line 11, then the Major.
SPEED = 'c1-r1-ears-1'
SAVED = 'c1-r1-ears-2'
SYNTH = '"goal": "Group the listed'
SPEED_CAUSE = 'no number says how fast'
SAVED_CAUSE = 'one line holds two behaviours'
SPEED_FIXED = WORK.replace('2. The system shall respond quickly.',
                           '2. The system shall respond within 2 seconds.')
BOTH_FIXED = SPEED_FIXED.replace(
    '1. The system shall store the file and show Saved.',
    '1. The system shall store the file.\n'
    '3. The system shall show Saved after storing.')


def round_one():
    """Round 1: a Blocker (speed) and a Major (store and show)."""
    return [clean('intent'), step('ears', discovery({
        'ears.one-thing': [finding('Major', STORE, 9)],
        'ears.testable': [finding('Blocker', QUICK, 11)]}))]


def synthesizer(groups):
    """A synthesizer step: groups is [(cause line, [ids])]."""
    return {'when': [SYNTH], 'answer': {'causes': [
        {'cause': line, 'findings': ids} for line, ids in groups]}}


TWO_CAUSES = synthesizer([(SAVED_CAUSE, [SAVED]), (SPEED_CAUSE, [SPEED])])


def fixer(text, cause_line):
    """The fixer for one cause: it writes its copy."""
    return {'when': [scenario.FIXER, cause_line], 'write': {TARGET: text},
            'answer': {'results': []}}


def check(cause_line, verdicts, breaks=(), when=()):
    """The one checker of a cause's fix: verdicts is {id: result}; breaks
    are the problems it says the change created."""
    return {'when': [scenario.FIX_CHECK, cause_line] + list(when),
            'answer': {'results': [{'finding': i, 'result': r,
                                    'evidence': 'line 11'}
                                   for i, r in verdicts.items()],
                       'breaks': list(breaks)}}


def broken(quote, line, caused_by, severity='Major'):
    """A break finding naming the changed lines that caused it."""
    one = finding(severity, quote, line)
    one['item'] = 'ears.testable'
    one['caused_by'] = [{'file': TARGET, 'line': n} for n in caused_by]
    return one


def pilot(test, **settings):
    """Returns a scenario with the pilot on."""
    return scenario.Scenario(test, pilot_causes=True, **settings)


def fixer_calls(s):
    """Returns the cards of the fixer's calls, oldest first."""
    return [json.loads(c['prompt']) for c in s.fake.calls()
            if scenario.FIXER in c['prompt']]


class SynthesizerTest(unittest.TestCase):
    """Piece 1: round 1's findings grouped by cause."""

    def test_causes_are_kept_graded_by_code_and_shown_first(self):
        """Guards: a strong review's 17 findings fixed as 17 unrelated spots,
        and a model shaping grades it may not set."""
        s = pilot(self)
        s.fake.plan(round_one() + [synthesizer(
            [('the requirements are written as wishes', [SAVED, SPEED])])])
        out, _ = s.review()
        self.assertEqual(out['state'], 'fixing')
        record = s.store.read_causes(1)
        self.assertEqual(record['source'], 'synthesizer')
        self.assertEqual([(c['cause'], c['grade'], sorted(c['findings']))
                          for c in record['causes']],
                         [('the requirements are written as wishes',
                           'Blocker', sorted([SAVED, SPEED]))])
        card = s.cards(SYNTH)[0]
        self.assertEqual(sorted(f['id'] for f in card['findings']),
                         sorted([SAVED, SPEED]))
        self.assertNotIn('severity', card['findings'][0])
        report = s.report()
        self.assertIn('## Causes', report)
        self.assertNotIn('## Findings that block', report)
        head = report.index('Cause 1 (Blocker): the requirements are written')
        self.assertLess(head, report.index(SPEED))
        self.assertLess(head, report.index(SAVED))

    def test_a_grouping_that_loses_a_finding_falls_back_one_per_finding(self):
        """Guards: a finding silently dropped by the grouping model."""
        s = pilot(self)
        s.fake.plan(round_one() + [synthesizer([('one cause', [SPEED])])])
        out, _ = s.review()
        self.assertEqual(out['state'], 'fixing')
        record = s.store.read_causes(1)
        self.assertEqual(record['source'], 'one_per_finding')
        self.assertEqual(sorted(c['findings'][0] for c in record['causes']),
                         sorted([SAVED, SPEED]))
        self.assertIn(f'findings in no cause: {SAVED}', s.report())
        self.assertIn('One cause per finding', s.report())

    def test_a_failed_synthesizer_falls_back_and_the_review_goes_on(self):
        """Guards: a review stopped by a failed grouping step."""
        s = pilot(self)
        s.fake.plan(round_one())
        out, _ = s.review()
        self.assertEqual((out['state'], out['unmarked']),
                         ('fixing', [SPEED, SAVED]))
        self.assertEqual(s.store.read_causes(1)['source'], 'one_per_finding')
        self.assertIn('the synthesizer failed', s.report())


class FixByCauseTest(unittest.TestCase):
    """Piece 2: the fixer runs once per cause, each fix checked before the
    next cause."""

    def _fixing(self, plan=None, **settings):
        s = pilot(self, **settings)
        s.fake.plan(round_one() + [plan or TWO_CAUSES])
        s.review()
        mark_all(s)
        return s

    def test_each_cause_is_fixed_and_checked_alone_blocker_first(self):
        """Guards: one fixer fixing everything at once, its fixes breaking
        each other with no way to tell which did it."""
        s = self._fixing()
        s.fake.plan([fixer(SPEED_FIXED, SPEED_CAUSE),
                     check(SPEED_CAUSE, {SPEED: 'fixed'}),
                     fixer(BOTH_FIXED, SAVED_CAUSE),
                     check(SAVED_CAUSE, {SAVED: 'fixed'})])
        out, code = s.review()
        self.assertEqual((out['state'], out['round'], code), ('passed', 2, 0))
        self.assertEqual(s.read(), BOTH_FIXED)
        cards = fixer_calls(s)
        self.assertEqual([(c['cause'], [f['id'] for f in c['findings']])
                          for c in cards],
                         [(SPEED_CAUSE, [SPEED]), (SAVED_CAUSE, [SAVED])])
        self.assertEqual(cards[0]['work_files'], [TARGET])
        self.assertIn('every file of the work', cards[0]['fix_the_class'])
        # One checker process per cause: fixed or not and breaks, together.
        checks = [c for c in s.fake.calls()
                  if scenario.FIX_CHECK in c['prompt']]
        self.assertEqual([[f['id'] for f in json.loads(c['prompt'])[
            'findings']] for c in checks], [[SPEED], [SAVED]])
        self.assertEqual([c for c in s.fake.calls()
                          if scenario.BREAK in c['prompt']], [])
        argv = checks[0]['argv']
        self.assertIn('"breaks"', argv[argv.index('--json-schema') + 1])

    def test_the_checker_runs_on_sonnet_and_sees_excerpts_not_whole_files(
            self):
        """Guards: a strong review costing twice its limit because each
        cause checker read both whole files on Opus (USD 1.70 a cause)."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]),
                         work=WORK + ''.join(f'Note {n}.\n'
                                             for n in range(1, 61)))
        fixed = s.read().replace('2. The system shall respond quickly.',
                                 '2. The system shall respond within 2 '
                                 'seconds.')
        s.fake.plan([fixer(fixed, 'all one'),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'})])
        s.review()
        call = next(c for c in s.fake.calls()
                    if scenario.FIX_CHECK in c['prompt'])
        argv = call['argv']
        self.assertEqual((argv[argv.index('--model') + 1],
                          argv[argv.index('--effort') + 1]),
                         ('sonnet', 'medium'))
        work_files = [f for f in call['files'] if not f.startswith(
            'knowledge/') and f != 'scope.json']
        self.assertEqual(work_files, ['changes.md', 'findings.md'])
        self.assertNotIn('Note 60.', call['prompt'])
        excerpts = causes.finding_excerpts(
            files.Work([TARGET], {TARGET: WORK + 'x\n' * 60}, {}),
            files.Work([TARGET], {TARGET: fixed}, {}),
            [f for f in s.findings() if f['id'] == SPEED], 10)
        self.assertIn('respond quickly', excerpts)
        self.assertIn('respond within 2 seconds', excerpts)
        self.assertNotIn('Note 60.', excerpts)
        record = s.store.read_causes(1)
        self.assertTrue(all(c['tries'][-1]['kept'] for c in record['causes']))

    def test_a_kept_fix_whose_break_joins_the_cause_is_fixed_at_once(self):
        """Guards: every fix thrown away for a minor break, so nothing is
        ever fixed (the pilot's first strong run: 17 breaks, USD 12.33,
        nothing fixed)."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]))
        bad = broken('respond within 2 seconds', 12, [12])
        final = BOTH_FIXED.replace('within 2 seconds',
                                   'within 2 seconds, measured at the server')
        s.fake.plan([fixer(BOTH_FIXED, 'all one'),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'}, [bad]),
                     dict(fixer(final, 'c1-r2-break-1')),
                     check('all one', {'c1-r2-break-1': 'fixed'},
                           when=['c1-r2-break-1'])])
        out, code = s.review()
        self.assertEqual((out['state'], out['round'], code), ('passed', 2, 0))
        self.assertEqual(s.read(), final)
        cards = fixer_calls(s)
        self.assertEqual([sorted(f['id'] for f in c['findings'])
                          for c in cards],
                         [sorted([SPEED, SAVED]), ['c1-r2-break-1']])
        joined = next(f for f in s.findings() if f['id'] == 'c1-r2-break-1')
        self.assertEqual((joined['status'], joined['caused_by']),
                         ('fixed', [{'file': TARGET, 'line': 12}]))
        self.assertIn('c1-r2-break-1', s.store.read_causes(1)['causes'][0][
            'findings'])
        self.assertEqual(s.store.records()[-1]['change_findings'],
                         ['c1-r2-break-1'])
        self.assertIn('`c1-r2-break-1`', s.report())

    def test_a_second_break_is_left_open_for_the_cause_finder(self):
        """Guards: a fixer chasing its own breaks without end."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]))
        first = broken('respond within 2 seconds', 11, [11])
        second = broken('show Saved after storing', 10, [10])
        s.fake.plan([fixer(SPEED_FIXED, 'all one'),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'},
                           [first]),
                     fixer(BOTH_FIXED, 'c1-r2-break-1'),
                     check('all one', {'c1-r2-break-1': 'fixed'}, [second],
                           when=['c1-r2-break-1']),
                     scenario.cause()])
        out, _ = s.review()
        self.assertEqual(s.read(), BOTH_FIXED)
        status = {f['id']: f['status'] for f in s.findings()}
        self.assertEqual(status['c1-r2-break-1'], 'fixed')
        self.assertEqual(status['c1-r2-break-2'], 'open')
        self.assertEqual(len(fixer_calls(s)), 2)
        self.assertEqual(len(s.cards(scenario.CAUSE)), 1)
        self.assertEqual(out['unmarked'], ['c1-r2-break-2'])

    def test_a_blocker_break_discards_the_fix(self):
        """Guards: a fix that broke something badly written over the
        person's work."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]))
        bad = broken('respond within 2 seconds', 11, [11], 'Blocker')
        s.fake.plan([fixer(SPEED_FIXED, 'all one'),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'},
                           [bad])])
        out, _ = s.review()
        self.assertEqual(s.read(), WORK)
        self.assertEqual((out['state'], out['round']), ('fixing', 2))
        self.assertEqual(sorted(out['unmarked']), sorted([SAVED, SPEED]))
        self.assertIn('fix not kept: it broke (Blocker)', s.report())
        self.assertNotIn('c1-r2-break-1', [f['id'] for f in s.findings()])

    def test_a_break_naming_lines_outside_the_diff_is_a_late_find(self):
        """Guards: a break checker blaming this fix for a problem the fix
        did not touch, which would block a good fix."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]))
        elsewhere = broken('Save a file and tell the person it saved', 5,
                           [5])
        s.fake.plan([fixer(BOTH_FIXED, 'all one'),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'},
                           [elsewhere])])
        out, code = s.review()
        self.assertEqual((out['state'], code), ('passed', 0))
        self.assertEqual(s.read(), BOTH_FIXED)
        self.assertEqual(out['late_finds'], 1)
        self.assertEqual(s.cycle()['late'][0]['id'], 'c1-r2-late-1')

    def test_a_cause_that_fails_twice_goes_to_the_cause_finder(self):
        """Guards: the same wall hit again and again (the cause finder never
        ran in 895 findings)."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]))
        for round_number in (2, 3):
            s.fake.plan([fixer(SPEED_FIXED, 'all one'),
                         check('all one', {SPEED: 'fixed',
                                           SAVED: 'not_fixed'}),
                         scenario.cause()])
            out, _ = s.review()
            self.assertEqual(out['round'], round_number)
            if round_number == 2:
                self.assertEqual(s.cards(scenario.CAUSE), [])
                mark_all(s)
        calls = s.cards(scenario.CAUSE)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['cause'], 'all one')
        self.assertTrue(calls[0]['tries'])
        self.assertEqual(s.store.read_causes(1)['causes'][0]['failures'], 0)
        self.assertEqual(s.read(), WORK)

    def test_a_failing_test_command_is_a_break_and_runs_in_a_copy(self):
        """Guards: a fix that fails the project's tests kept, or the tests
        run in the person's real project."""
        command = ('touch ran-here; grep -q "within 2 seconds" '
                   'docs/requirements.md && exit 1 || exit 0')
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]),
                         test_command=command)
        s.fake.plan([fixer(SPEED_FIXED, 'all one'),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'})])
        s.review()
        self.assertEqual(s.read(), WORK)
        self.assertFalse(os.path.exists(os.path.join(s.project, 'ran-here')))
        self.assertIn('the test command failed (exit 1)', s.report())

    def test_a_real_file_changed_during_a_fix_is_never_overwritten(self):
        """Guards: the person's own edit lost under the fixer's copy (N4)."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]))
        mine = WORK + '\nThe author was here.\n'
        path = os.path.join(s.project, *TARGET.split('/'))
        s.fake.plan([dict(fixer(BOTH_FIXED, 'all one'),
                          write={TARGET: BOTH_FIXED, path: mine}),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'})])
        s.review()
        self.assertEqual(s.read(), mine)
        self.assertIn('file_changed: docs/requirements.md changed', s.report())

    def test_a_fix_back_to_an_earlier_state_goes_to_the_cause_finder(self):
        """Guards: a fixer going round in circles, undoing and redoing."""
        s = self._fixing(synthesizer([('all one', [SAVED, SPEED])]))
        s.fake.plan([fixer(WORK, 'all one'), scenario.cause()])
        out, _ = s.review()
        self.assertEqual(out['round'], 2)
        self.assertIn('back to a state seen before', s.report())
        self.assertEqual(len(s.cards(scenario.CAUSE)), 1)
        self.assertEqual(s.cards(scenario.FIX_CHECK), [])

    def test_the_size_budget_holds_for_the_whole_round(self):
        """Guards: many small fixes that each fit the budget growing the work
        far past it together."""
        s = self._fixing()
        grown = SPEED_FIXED + 'a\nb\nc\nd\n'
        s.fake.plan([fixer(grown, SPEED_CAUSE),
                     check(SPEED_CAUSE, {SPEED: 'fixed'}),
                     fixer(grown + 'e\nf\ng\nh\n', SAVED_CAUSE)])
        out, _ = s.review()
        self.assertEqual(s.read(), grown)
        status = {f['id']: f['status'] for f in s.findings()}
        self.assertEqual(status, {SPEED: 'fixed', SAVED: 'open'})
        self.assertIn('over its budget of 16', s.report())
        self.assertEqual(out['state'], 'fixing')

    def test_a_fix_editing_the_test_commands_files_is_refused(self):
        """Guards: a fixer choosing what the tests check."""
        before = files.Work(['tests/test_x.py'], {'tests/test_x.py': 'a\n'},
                            {})
        after = before.with_texts({'tests/test_x.py': 'b\n'})
        settings = {'test_command': 'python -m unittest',
                    'test_paths': ['tests/**']}
        self.assertIn('a file the test command runs; refused',
                      causes.test_refusal('/nonexistent', settings, before,
                                          after))


class MoneyTest(unittest.TestCase):
    """Piece 3 of the cost change: the money limit."""

    def test_a_review_stops_at_the_limit_and_goes_on_when_it_is_raised(self):
        """Guards: a review spending twice its pass line (USD 23.91 against
        12) with nothing to stop it, and a raised limit redoing paid work."""
        s = pilot(self, money_limit_usd={'medium': 5})
        s.fake.plan([step('intent', {'items': []}, cost=2),
                     step('ears', discovery({
                         'ears.one-thing': [finding('Major', STORE, 9)],
                         'ears.testable': [finding('Blocker', QUICK, 11)]}),
                          cost=2),
                     dict(synthesizer([('all one', [SAVED, SPEED])]),
                          cost=0.5)])
        s.review()
        mark_all(s)
        s.fake.plan([dict(fixer(BOTH_FIXED, 'all one'), cost=1),
                     check('all one', {SPEED: 'fixed', SAVED: 'fixed'})])
        out, _ = s.review()
        self.assertEqual((out['state'], out['waiting_for']),
                         ('waiting_for_person', 'money_limit'))
        self.assertEqual(s.read(), WORK)
        first = fixer_calls(s)
        self.assertEqual(len(first), 1)
        argv = next(c['argv'] for c in s.fake.calls()
                    if scenario.FIXER in c['prompt'])
        self.assertEqual(argv[argv.index('--max-budget-usd') + 1], '0.5000')
        self.assertEqual(s.cards(scenario.FIX_CHECK), [])
        report = s.report()
        self.assertIn('Money: USD 5.50 spent of a limit of USD 5.00', report)
        self.assertIn('discovery USD 4.00, fixer USD 1.00, synthesizer USD '
                      '0.50', report)
        calls = len(s.fake.calls())
        out, _ = s.review()
        self.assertEqual(out['waiting_for'], 'money_limit')
        self.assertEqual(len(s.fake.calls()), calls)
        path = os.path.join(s.home, '.claude', 'fresheyes', 'settings.json')
        with open(path, encoding='utf-8') as handle:
            values = json.load(handle)
        values['money_limit_usd'] = {'medium': 20}
        support.write_user_settings(s.home, values)
        out, code = s.review()
        self.assertEqual((out['state'], code), ('passed', 0))
        self.assertEqual(s.read(), BOTH_FIXED)
        self.assertEqual(len(fixer_calls(s)), 1)
        self.assertEqual(len(s.cards(scenario.FIX_CHECK)), 1)
        argv = next(c['argv'] for c in s.fake.calls()
                    if scenario.FIX_CHECK in c['prompt'])
        self.assertEqual(argv[argv.index('--max-budget-usd') + 1], '14.5000')


class ReviewMoneyTest(unittest.TestCase):
    """The money limit is per review, not per cycle."""

    def test_a_new_cycle_counts_the_earlier_cycles_spend(self):
        """Guards: a rewrite resetting the money count, so a review could
        spend its limit once per cycle."""
        s = pilot(self, money_limit_usd={'medium': 5})
        s.fake.plan([step('intent', {'items': []}, cost=2),
                     step('ears', discovery({
                         'ears.one-thing': [finding('Major', STORE, 9)],
                         'ears.testable': [finding('Blocker', QUICK, 11)]}),
                          cost=2),
                     dict(synthesizer([('all one', [SAVED, SPEED])]),
                          cost=1)])
        s.review()
        s.write(WORK + '3. The system shall print it.\n')
        calls = len(s.fake.calls())
        s.fake.plan([clean('intent'), step('ears', discovery({}))])
        out, _ = s.review()
        self.assertEqual(s.store.read_cycle(1)['state'], 'rewritten')
        self.assertEqual((out['cycle'], out['state'], out['waiting_for']),
                         (2, 'waiting_for_person', 'money_limit'))
        self.assertEqual(len(s.fake.calls()), calls)
        self.assertIn('Money: USD 5.00 spent of a limit of USD 5.00',
                      s.report())


PADDING = ''.join(f'Note {n}.\n' for n in range(1, 41))


class RecheckTest(unittest.TestCase):
    """Piece 3: recheck after hand fixes."""

    def _author(self, work=WORK):
        s = pilot(self, work=work)
        s.fake.plan(round_one() + [TWO_CAUSES])
        out, _ = s.review(options={'fixer': 'author'})
        self.assertEqual(out['state'], 'fixing')
        return s

    def test_recheck_checks_only_the_named_findings(self):
        """Guards: a hand fix that needs a whole new review to be checked."""
        s = self._author()
        s.write(SPEED_FIXED)
        s.fake.plan([scenario.fix_check({SPEED: 'fixed'}),
                     scenario.break_check()])
        out, _ = controller.recheck(s.project, TARGET, [SPEED],
                                    cwd=s.project)
        self.assertEqual((out['cycle'], out['round'], out['state']),
                         (1, 2, 'fixing'))
        status = {f['id']: f['status'] for f in s.findings()}
        self.assertEqual(status, {SPEED: 'fixed', SAVED: 'open'})
        checks = s.cards(scenario.FIX_CHECK)
        self.assertEqual([[f['id'] for f in c['findings']] for c in checks],
                         [[SPEED]])
        self.assertEqual(len(s.cards('the ears checklist')), 1)

    def test_a_large_hand_edit_does_not_start_a_new_cycle(self):
        """Guards: 38 hand fixes read as a rewrite, restarting the whole
        review (17 reviews ended "rewritten", USD 19.48)."""
        s = self._author(WORK + PADDING)
        rewritten = ''.join(f'Rewritten note {n}.\n' for n in range(1, 41))
        s.write(SPEED_FIXED + PADDING[:PADDING.index('Note 11.')] +
                rewritten)
        s.fake.plan([scenario.fix_check({SPEED: 'fixed'}),
                     scenario.break_check()])
        out, _ = controller.recheck(s.project, TARGET, [SPEED],
                                    cwd=s.project)
        self.assertEqual((out['cycle'], out['round']), (1, 2))
        self.assertEqual(len(s.store.cycles()), 1)
        self.assertEqual(len(s.cards('the ears checklist')), 1)
        report = s.report()
        self.assertIn('New work, not reviewed', report)
        self.assertIn(f'{TARGET} lines 22-', report)
        out, _ = s.review()
        self.assertEqual((out['cycle'], out['state']), (1, 'fixing'))
        self.assertEqual(len(s.store.cycles()), 1)

    def test_recheck_refuses_a_fresh_fixer_review(self):
        """Guards: recheck used to slip hand edits past a fresh fixer's
        review."""
        s = pilot(self)
        s.fake.plan(round_one() + [TWO_CAUSES])
        s.review()
        s.write(SPEED_FIXED)
        with self.assertRaises(controller.ReviewError) as caught:
            controller.recheck(s.project, TARGET, [SPEED], cwd=s.project)
        self.assertIn('recheck is for hand fixes', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
