"""Phase 4: the cause finder, rulings, the write lock, timeouts, and the
automatic review."""

import datetime
import json
import os
import subprocess
import unittest
from unittest import mock

import scenario
from scenario import (clean, fixer, fix_check, break_check, cause, mark_all,
                      round_one_two_findings, FIXED, TARGET)
import support
from fresheyes import constants
from fresheyes import controller
from fresheyes import fixing
from fresheyes import hook_prompt
from fresheyes import hook_queue
from fresheyes import hook_review
from fresheyes import hook_stop
from fresheyes import hook_write_lock
from fresheyes import queue
from fresheyes import run as run_lib
from fresheyes import state
from fresheyes import userconfig

ONE = 'c1-r1-ears-1'
TWO = 'c1-r1-ears-2'


def _write_event(s, name=TARGET):
    return json.dumps({'tool_name': 'Write', 'cwd': s.project,
                       'session_id': 'sess', 'tool_input': {
                           'file_path': os.path.join(s.project, name)}})


def _stop(s):
    return s.stop_event()


def _env():
    return support.clean_environ()


class AutomaticReviewTest(unittest.TestCase):
    """The background review: one per change, decision or ruling."""

    def test_turn_that_changed_a_requirements_file_runs_one_review(self):
        """Harm: a skipped review, or one the person turned off still
        running."""
        s = scenario.Scenario(self, auto_review='on')
        hook_queue.main(_write_event(s), _env())
        self.assertEqual(queue.targets(s.project), [TARGET])
        s.fake.plan(round_one_two_findings())
        text = hook_review.handle(_stop(s), _env())
        self.assertIn('fixing', text)
        self.assertIn('fresheyes decide', text)
        self.assertEqual(queue.targets(s.project), [])
        self.assertEqual(hook_review.main(json.dumps(_stop(s)), _env()),
                         ('', 0))
        clean_run = scenario.Scenario(self, auto_review='on')
        hook_queue.main(_write_event(clean_run), _env())
        clean_run.fake.plan([clean('intent'), clean('ears')])
        self.assertIsNone(hook_review.handle(_stop(clean_run), _env()))
        self.assertEqual(clean_run.cycle()['state'], 'passed')
        off = scenario.Scenario(self, auto_review=False)
        hook_queue.main(_write_event(off), _env())
        self.assertEqual(queue.targets(off.project), [])
        queue.add(off.project, TARGET, 'write')
        self.assertIsNone(hook_review.handle(_stop(off), _env()))
        self.assertEqual(off.fake.calls(), [])

    def test_file_changed_by_a_bash_command_is_queued(self):
        """Harm: a file written through Bash never reviewed."""
        from fresheyes import hook_bash_start  # pylint: disable=import-outside-toplevel
        s = scenario.Scenario(self, auto_review='on')
        event = {'tool_name': 'Bash', 'cwd': s.project, 'session_id': 'b1',
                 'tool_input': {'command': 'sed -i "" s/x/y/ docs/x.md'}}
        hook_bash_start.main(json.dumps(event), _env())
        s.write(scenario.WORK + 'more\n')
        s.write('notes\n', 'notes.md')
        hook_queue.main(json.dumps(event), _env())
        self.assertEqual(queue.targets(s.project), [TARGET])

    def test_decide_or_ruling_queues_again_and_a_wait_wakes_once(self):
        """Harm: a writer woken for ever; a fix round that never starts."""
        s = scenario.Scenario(self, auto_review='on')
        queue.add(s.project, TARGET, 'write')
        s.fake.plan(round_one_two_findings())
        hook_review.handle(_stop(s), _env())
        controller.decide(s.project, TARGET, ONE, 'contest', 'one response',
                          cwd=s.project)
        controller.decide(s.project, TARGET, TWO, 'contest', 'testable',
                          cwd=s.project)
        self.assertEqual(queue.targets(s.project), [TARGET])
        text = hook_review.handle(_stop(s), _env())
        self.assertIn('waits for you (contests)', text)
        self.assertIsNone(hook_review.handle(_stop(s), _env()))
        out, _ = hook_prompt.main(json.dumps({
            'cwd': s.project, 'session_id': 'sess',
            'prompt': f'fresheyes rule {TARGET} {ONE} uphold\n'
                      f'fresheyes rule {TARGET} {TWO} overrule'}), _env())
        self.assertIn('ruling recorded', out)
        self.assertEqual(queue.targets(s.project), [TARGET])
        text = hook_review.handle(_stop(s), _env())
        self.assertIn('fixing', text)

    def test_automatic_pass_with_a_warning_wakes_and_starts_with_it(self):
        """Harm: a skipped check or a late Blocker passed in silence."""
        s = scenario.Scenario(self, auto_review='on',
                              work='# R\n\n1. It shall save.\n', chat=None)
        queue.add(s.project, TARGET, 'write')
        s.fake.plan([clean('ears')])
        text = hook_review.handle(_stop(s), _env())
        self.assertTrue(text.startswith('fresheyes: WARNING: intent not '
                                        'judged'))
        self.assertTrue(s.report().split('\n')[2].startswith('**Warning:**'))

    def test_hook_review_with_parallel_set_says_each_wave_ran_at_once(self):
        """Harm: a hub switch that silently does nothing."""
        s = scenario.Scenario(self, auto_review='on', parallel=2)
        queue.add(s.project, TARGET, 'write')
        s.fake.plan(round_one_two_findings())
        hook_review.handle(_stop(s), _env())
        self.assertIn('ran each wave of processes at once (parallel 2',
                      s.report())

    def test_hook_with_defaults_fits_1000_s_and_one_that_cannot_is_incomplete(
            self):
        """Harm: a hook killed half-written."""
        now = [0.0]
        fits = hook_review.budget(0.0, lambda: now[0])
        for start in (0, 300, 600):
            now[0] = start
            self.assertTrue(fits(300))
        now[0] = 701
        self.assertFalse(fits(300))
        s = scenario.Scenario(self, auto_review='on')
        out, _ = s.review(from_hook=True, budget=lambda deadline: False)
        self.assertEqual((out['state'], out['round']), ('incomplete', 1))
        self.assertEqual(s.fake.calls(), [])

    def test_a_hook_killed_in_a_wave_leaves_an_incomplete_round(self):
        """Harm: a hook killed half-written."""
        s = scenario.Scenario(self, auto_review='on')
        with mock.patch.object(run_lib, 'run_all', side_effect=SystemExit):
            with self.assertRaises(SystemExit):
                s.review(from_hook=True, budget=lambda deadline: True)
        cycle = s.cycle()
        self.assertEqual((cycle['state'], cycle['round'], cycle['resume']),
                         ('incomplete', 1, 'finding'))

    def test_hook_killed_after_write_back_keeps_target_and_record_agreeing(
            self):
        """Harm: a target changed by a round the record discards."""
        s = scenario.Scenario(self, auto_review='on')
        s.fake.plan(round_one_two_findings())
        s.review()
        mark_all(s)
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check()])
        with mock.patch.object(fixing, 'finish_write_back',
                               side_effect=SystemExit):
            with self.assertRaises(SystemExit):
                s.review(from_hook=True, budget=lambda deadline: True)
        self.assertEqual(s.read(), FIXED)
        out, _ = s.review()
        self.assertEqual(out['state'], 'passed')
        self.assertEqual(s.store.read_copy(1, 2).text(scenario.TARGET),
                         s.read())
        self.assertEqual(s.store.records()[-1]['round'], 2)

    def test_write_back_killed_before_the_target_is_written_is_redone(self):
        """Harm: a target left without the fix the record keeps."""
        s = scenario.Scenario(self, auto_review='on')
        s.fake.plan(round_one_two_findings())
        s.review()
        mark_all(s)
        s.fake.plan([fixer(FIXED), fix_check({ONE: 'fixed', TWO: 'fixed'}),
                     break_check()])
        real = state.write_text

        def dies(path, text):
            if path == s.store.work_path():
                raise SystemExit
            real(path, text)
        with mock.patch.object(fixing.state, 'write_text', side_effect=dies):
            with self.assertRaises(SystemExit):
                s.review()
        self.assertEqual(s.read(), scenario.WORK)
        out, _ = s.review()
        self.assertEqual((out['state'], s.read()), ('passed', FIXED))


class WakeTextTest(unittest.TestCase):
    """What the woken writer is told it can run and must not do."""

    def test_every_command_shown_is_the_front_doors_full_path(self):
        """Harm: a woken session told to run `fresheyes decide`, which is
        not on its PATH, so it can never record a mark."""
        command = userconfig.bin_command()
        self.assertTrue(os.access(os.path.join(support.REPO_ROOT, 'bin',
                                               'fresheyes'), os.X_OK))
        s = scenario.Scenario(self, auto_review='on')
        queue.add(s.project, TARGET, 'write')
        s.fake.plan(round_one_two_findings())
        text = hook_review.handle(_stop(s), _env())
        self.assertIn(f'Mark each finding: {command} decide {TARGET}', text)
        line = text.splitlines()[0]
        self.assertIn(f'{command} decide {TARGET} <id> fix|contest', line)
        self.assertNotRegex(text, r'(^|[\s:])fresheyes (decide|status)')
        done = subprocess.run(f'{command} status {TARGET}', shell=True,
                              cwd=s.project, env=dict(os.environ),
                              text=True, capture_output=True, check=False)
        self.assertEqual(json.loads(done.stdout)['state'], 'fixing')

    def test_wake_with_a_fresh_fixer_says_not_to_edit_the_work(self):
        """Harm: the woken writer fixing its own work, which reads as new
        work and ends the cycle rewritten."""
        s = scenario.Scenario(self, auto_review='on')
        queue.add(s.project, TARGET, 'write')
        s.fake.plan(round_one_two_findings())
        text = hook_review.handle(_stop(s), _env())
        self.assertIn('do not edit the work yourself: mark each finding fix '
                      'or contest, and a fresh fixer makes the fixes', text)
        author = scenario.Scenario(self, auto_review='on', fixer='author')
        queue.add(author.project, TARGET, 'write')
        author.fake.plan(round_one_two_findings())
        self.assertNotIn('do not edit',
                         hook_review.handle(_stop(author), _env()))

    def test_bash_start_is_kept_in_the_state_folder_and_removed(self):
        """Harm: fresheyes writing outside its three places, and leaving a
        file behind for every Bash call."""
        from fresheyes import hook_bash_start  # pylint: disable=import-outside-toplevel
        s = scenario.Scenario(self, auto_review='on')
        event = {'tool_name': 'Bash', 'cwd': s.project, 'session_id': 'b2',
                 'tool_input': {'command': 'true'}}
        hook_bash_start.main(json.dumps(event), _env())
        path = hook_bash_start.start_file(s.project, 'b2')
        self.assertTrue(path.startswith(state.state_root(s.project) + os.sep))
        self.assertTrue(os.path.exists(path))
        hook_queue.main(json.dumps(event), _env())
        self.assertFalse(os.path.exists(path))
        self.assertFalse(os.path.exists(os.path.join(
            os.environ['TMPDIR'], 'fresheyes-bash-starts')))


class ProjectRootTest(unittest.TestCase):
    """Hooks and the front door find one project root."""

    def test_session_started_in_a_subfolder_keeps_one_root(self):
        """Harm: a session started in a subfolder splitting the state, the
        write lock guarding the wrong folder, rulings refused."""
        top = support.new_project(self)
        subprocess.run(['git', 'init', '-q'], cwd=top, check=True)
        sub = os.path.join(top, 'docs')
        os.makedirs(sub)
        hook_env = dict(_env(), **{constants.PROJECT_DIR_ENV: sub})
        from fresheyes import hook_input  # pylint: disable=import-outside-toplevel
        from fresheyes import project  # pylint: disable=import-outside-toplevel
        self.assertEqual(hook_input.project_root({'cwd': sub}, hook_env), top)
        self.assertEqual(project.root(_env(), cwd=sub), top)
        self.assertEqual(project.root(hook_env, cwd=top), top)
        answer = hook_write_lock.decide({
            'tool_name': 'Write', 'cwd': sub, 'tool_input': {
                'file_path': os.path.join(top, '.fresheyes', 'x.json')}},
            hook_env)
        self.assertIsNotNone(answer)


class CauseFinderTest(unittest.TestCase):
    """A repair that fails twice goes back to its cause."""

    def _two_failures(self, **settings):
        s = scenario.Scenario(self, **settings)
        s.fake.plan(round_one_two_findings())
        s.review()
        for number in (1, 2):
            mark_all(s)
            s.fake.plan([fixer(s.read() + f'try {number}\n'),
                         fix_check({ONE: 'fixed', TWO: 'not_fixed'}),
                         break_check(), cause()])
            out, _ = s.review()
        return s, out

    def test_two_failed_repairs_run_a_cause_finder_for_the_next_fixer(self):
        """Harm: the same wall hit again."""
        s, out = self._two_failures(levels={'medium': {'round_cap': 4}})
        self.assertEqual(out['state'], 'fixing')
        self.assertEqual(out['proposals'][0]['proposal'], 'c1-cause-1')
        self.assertEqual(out['proposals'][0]['finding'], TWO)
        card = s.cards(scenario.CAUSE)[-1]
        self.assertEqual([t['round'] for t in card['tries']], [2, 3])
        self.assertEqual(s.findings()[1]['failed_repairs'], 0)
        self.assertIn('the check line is read', s.report())
        mark_all(s)
        s.fake.plan([fixer(FIXED), fix_check({TWO: 'fixed'}), break_check()])
        s.review()
        fixer_card = s.cards(scenario.FIXER)[-1]
        self.assertEqual(fixer_card['findings'][0]['cause_proposals'][0][
            'proposal'], 'c1-cause-1')

    def test_in_the_cap_round_the_person_gets_the_cause(self):
        """Harm: the person asked to step back without the cause."""
        s, out = self._two_failures()
        self.assertEqual((out['state'], out['waiting_for']),
                         ('waiting_for_person', 'round_cap'))
        self.assertEqual(len(out['proposals']), 1)
        self.assertIn('## Cause proposals', s.report())

    def test_a_failed_cause_finder_is_noted_and_the_cycle_goes_on(self):
        """Harm: a cycle stuck on a cause."""
        s = scenario.Scenario(self, levels={'medium': {'round_cap': 4}})
        s.fake.plan(round_one_two_findings())
        s.review()
        for number in (1, 2):
            mark_all(s)
            s.fake.plan([fixer(s.read() + f'try {number}\n'),
                         fix_check({ONE: 'fixed', TWO: 'not_fixed'}),
                         break_check(), {'when': [scenario.CAUSE],
                                         'exit': 1, 'repeat': True}])
            out, _ = s.review()
        self.assertEqual(out['state'], 'fixing')
        self.assertIn('the cause finder for c1-r1-ears-2 failed', s.report())
        self.assertEqual(s.findings()[1]['failed_repairs'], 0)

    def test_with_fixer_author_the_output_carries_the_cause(self):
        """Harm: the author fixing blind to the cause."""
        s = scenario.Scenario(self, fixer='author',
                              levels={'medium': {'round_cap': 4}})
        s.fake.plan(round_one_two_findings())
        s.review()
        for number in (1, 2):
            mark_all(s)
            s.write(s.read().replace('respond quickly',
                                     f'respond quickly{"!" * number}'))
            s.fake.plan([fix_check({ONE: 'fixed', TWO: 'not_fixed'}),
                         break_check(), cause()])
            out, _ = s.review()
        self.assertEqual(out['proposals'][0]['assumption'],
                         'the check line is read as part of the requirement')


class RulingsTest(unittest.TestCase):
    """Rulings come only from the person's typed line."""

    def _contested(self):
        s = scenario.Scenario(self)
        s.fake.plan(round_one_two_findings())
        s.review()
        mark_all(s, 'contest', 'fine as written')
        s.review()
        return s

    def _prompt(self, s, line):
        out, code = hook_prompt.main(json.dumps({
            'cwd': s.project, 'session_id': 'sess', 'prompt': line}), _env())
        self.assertEqual(code, 0)
        return json.loads(out)['hookSpecificOutput']['additionalContext']

    def test_a_typed_ruling_is_recorded_and_one_from_bash_or_a_file_is_not(
            self):
        """Harm: the author ruling on its own contest."""
        s = self._contested()
        self.assertIn('ruling recorded',
                      self._prompt(s, f'fresheyes rule {TARGET} {ONE} '
                                      'overrule it is fine'))
        rulings = s.store.read(1, 'rulings.jsonl')
        self.assertEqual((rulings[0]['on'], rulings[0]['ruling'],
                          rulings[0]['text'], rulings[0]['session']),
                         (ONE, 'overrule', 'it is fine', 'sess'))
        done = subprocess.run([support.BIN, 'rule', TARGET, TWO, 'overrule'],
                              cwd=s.project, capture_output=True, text=True,
                              check=False, env=dict(os.environ))
        self.assertEqual(done.returncode, constants.EXIT_ERROR)
        path = os.path.join(s.store.cycle_dir(1), 'rulings.jsonl')
        answer = hook_write_lock.decide({
            'tool_name': 'Bash', 'cwd': s.project, 'tool_input': {
                'command': f'echo x >> {path}'}}, _env())
        self.assertEqual(answer['hookSpecificOutput']['permissionDecision'],
                         'deny')
        self.assertEqual(len(s.store.read(1, 'rulings.jsonl')), 1)

    def test_each_ruling_leads_to_the_state_in_the_table(self):
        """Harm: a cycle with no way out."""
        s = self._contested()
        self.assertIn('refused', self._prompt(
            s, f'fresheyes rule {TARGET} cycle extra_round'))
        self._prompt(s, f'fresheyes rule {TARGET} {ONE} uphold')
        self.assertEqual(s.cycle()['state'], 'waiting_for_person')
        self._prompt(s, f'fresheyes rule {TARGET} {TWO} overrule')
        self.assertEqual(
            (s.cycle()['state'], [f['status'] for f in s.findings()]),
            ('fixing', ['open', 'ruled_away']))
        self._prompt(s, f'fresheyes rule {TARGET} {ONE} overrule')
        out, _ = s.review()
        self.assertEqual((out['state'], s.store.records()[-1]['ended_by']),
                         ('passed', 'person'))

        capped = scenario.Scenario(self, levels={'medium': {'round_cap': 2}})
        capped.fake.plan(round_one_two_findings())
        capped.review()
        mark_all(capped)
        capped.fake.plan([fixer(FIXED), fix_check({ONE: 'not_fixed',
                                                   TWO: 'fixed'}),
                          break_check()])
        out, _ = capped.review()
        self.assertEqual(out['waiting_for'], 'round_cap')
        self._prompt(capped, f'fresheyes rule {TARGET} cycle extra_round')
        self.assertEqual(capped.cycle()['state'], 'fixing')
        self.assertIn('refused', self._prompt(
            capped, f'fresheyes rule {TARGET} cycle extra_round'))

        failing = scenario.Scenario(self)
        failing.fake.plan([{'when': ['checklist'], 'exit': 1,
                            'repeat': True}])
        failing.review()
        out, _ = failing.review()
        self.assertEqual(out['waiting_for'], 'reviewers_failed')
        self._prompt(failing, f'fresheyes rule {TARGET} cycle retry')
        self.assertEqual(failing.cycle()['state'], 'incomplete')
        out, _ = failing.review()
        self.assertEqual(out['waiting_for'], 'reviewers_failed')
        self._prompt(failing, f'fresheyes rule {TARGET} cycle close')
        self.assertEqual(failing.cycle()['state'], 'closed_unresolved')
        self.assertIn('refused', self._prompt(
            failing, f'fresheyes rule {TARGET} cycle retry'))

    def test_upheld_finding_cannot_be_contested_again(self):
        """Harm: a contest the author never loses: after uphold, the same
        contest sent back to the person for ever."""
        s = self._contested()
        self._prompt(s, f'fresheyes rule {TARGET} {ONE} uphold\n'
                        f'fresheyes rule {TARGET} {TWO} overrule')
        self.assertEqual(s.cycle()['state'], 'fixing')
        with self.assertRaises(controller.ReviewError) as caught:
            controller.decide(s.project, TARGET, ONE, 'contest', 'again',
                              cwd=s.project)
        self.assertIn('contest is lost', str(caught.exception))
        out, _ = controller.decide(s.project, TARGET, ONE, 'fix',
                                   cwd=s.project)
        self.assertEqual(out['unmarked'], [])

    def test_waiting_target_adds_one_line_to_the_prompt(self):
        """Harm: a person never told a review waits for them."""
        s = self._contested()
        text = self._prompt(s, 'hello')
        self.assertEqual(text, f'fresheyes: {TARGET} waits for you '
                               f'(contests); {userconfig.bin_command()} '
                               f'status {TARGET}; worth it? type fresheyes '
                               f'worth {TARGET} yes|too_much|too_little')

    def test_person_timeout_closes_the_cycle_at_the_next_status(self):
        """Harm: a cycle open for ever."""
        s = self._contested()
        cycle = s.cycle()
        cycle['waiting_since'] = (datetime.datetime.now(
            datetime.timezone.utc) - datetime.timedelta(days=8)).isoformat()
        s.store.write_cycle(cycle)
        out, code = controller.status(s.project, TARGET, cwd=s.project)
        self.assertEqual((out['state'], code), ('closed_unresolved', 3))
        self.assertEqual(s.store.records()[-1]['ended_by'], 'timeout')


class WriteLockTest(unittest.TestCase):
    """The session cannot write fresheyes' own folders by accident."""

    def _decide(self, project, tool, **given):
        return hook_write_lock.decide({'tool_name': tool, 'cwd': project,
                                       'tool_input': given}, _env())

    def test_session_writes_to_the_state_folders_are_denied(self):
        """Harm: tampered or deleted verdicts or settings."""
        project = support.new_project(self)
        home = os.path.expanduser('~')
        denied = [
            ('Write', {'file_path': os.path.join(
                project, '.fresheyes', 'targets', 'x', 'list.json')}),
            ('Edit', {'file_path': '.fresheyes/targets/x/cycle-1/list.json'}),
            ('Write', {'file_path': os.path.join(
                home, '.claude', 'fresheyes', 'isolation.json')}),
            ('Bash', {'command': 'rm -rf .fresheyes'}),
            ('Bash', {'command': 'rm -rf .fresheyes/'}),
            ('Bash', {'command': 'cat x > ~/.claude/fresheyes/plugins.json'}),
            ('Bash', {'command': 'rm $HOME/.claude/fresheyes/isolation.json'}),
        ]
        for tool, given in denied:
            answer = self._decide(project, tool, **given)
            self.assertIsNotNone(answer, (tool, given))
            self.assertEqual(answer['hookSpecificOutput'][
                'permissionDecision'], 'deny')
        allowed = [
            ('Bash', {'command': 'cat .claude/fresheyes/settings.json'}),
            ('Bash', {'command': 'echo {} > .claude/fresheyes/settings.json'}),
            ('Write', {'file_path': os.path.join(
                project, '.claude', 'fresheyes', 'settings.json')}),
            ('Write', {'file_path': os.path.join(project, 'docs', 'a.md')}),
        ]
        for tool, given in allowed:
            self.assertIsNone(self._decide(project, tool, **given),
                              (tool, given))

    def test_hooks_exit_at_once_inside_a_fresheyes_process(self):
        """Harm: fresheyes' hooks firing inside its own reviewers."""
        inner = {constants.INNER_ENV: '1'}
        raw = json.dumps({'tool_name': 'Bash', 'tool_input': {
            'command': 'rm -rf .fresheyes'}, 'prompt': 'fresheyes rule x y z'})
        self.assertEqual(hook_write_lock.main(raw, inner), ('', 0))
        self.assertEqual(hook_prompt.main(raw, inner), ('', 0))
        self.assertEqual(hook_stop.main(raw, inner), ('', 0))
        self.assertEqual(hook_review.main(raw, inner), ('', 0))


if __name__ == '__main__':
    unittest.main()
