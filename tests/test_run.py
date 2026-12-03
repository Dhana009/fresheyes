"""Tests for fresheyes.run: the process command, run folders, deadlines."""

import json
import os
import re
import time
import unittest

import support
from fresheyes import run
from fresheyes import settings as settings_lib
from fresheyes import state

_SCHEMA = {'type': 'object', 'required': ['ok'],
           'properties': {'ok': {'type': 'boolean'}}}


class RunTest(unittest.TestCase):
    """run.py starts the fake claude as spec.md says and reads its answer."""

    def setUp(self):
        self.fake = support.FakeModel()
        self.fake.use(self)
        self.project = support.new_project(self)
        self.settings = settings_lib.load(self.project)
        self.settings['deadline_s'] = 10
        self.prompt = os.path.join(self.project, 'prompt.md')
        state.write_text(self.prompt, 'role\n')

    def job(self, **changes):
        folder = run.make_run_folder()
        self.addCleanup(run.remove_run_folder, folder)
        run.copy_text(folder, 'docs/requirements.md', 'the work\n')
        values = dict(step='discovery', card={'goal': 'judge it'},
                      schema=_SCHEMA, prompt_file=self.prompt,
                      run_folder=folder)
        values.update(changes)
        return run.Job(**values)

    def argv(self):
        return self.fake.calls()[-1]['argv']

    def flag(self, name):
        argv = self.argv()
        return argv[argv.index(name) + 1]

    def test_killed_process_takes_its_group_with_it(self):
        """Harm: orphan processes, still spending tokens after a deadline."""
        self.fake.plan([{'child': True, 'sleep': 30, 'answer': {'ok': True}}])
        self.settings['deadline_s'] = 2
        outcome = run.run_one(self.job(), self.settings, self.project)
        self.assertIn('no answer within 2 seconds', outcome.error)
        child = self.fake.child_pid()
        self.assertIsNotNone(child)
        for _ in range(50):
            if not state.pid_alive(child):
                break
            time.sleep(0.1)
        self.assertFalse(state.pid_alive(child))

    def test_command_carries_safe_mode_read_tools_model_effort_and_scope(self):
        """Harm: a reviewer run with the person's plugins, edit tools, MCP
        servers, or a model and effort nobody chose."""
        self.fake.plan([support.reply({'ok': True})])
        self.settings['steps']['discovery'] = {'model': 'haiku',
                                               'effort': 'low'}
        outcome = run.run_one(self.job(), self.settings, self.project)
        self.assertIsNone(outcome.error)
        argv = self.argv()
        for word in ('--safe-mode', '--no-session-persistence'):
            self.assertIn(word, argv)
        self.assertEqual(self.flag('--tools'), 'Read,Grep,Glob')
        self.assertEqual(self.flag('--disallowedTools'), 'mcp__*')
        self.assertEqual(self.flag('--max-turns'), '20')
        self.assertEqual(self.flag('--model'), 'haiku')
        self.assertEqual(self.flag('--effort'), 'low')
        self.assertEqual(json.loads(self.flag('--json-schema')), _SCHEMA)
        self.assertTrue(self.flag('--settings').endswith('/scope.json'))

    def test_card_goes_on_stdin_and_inner_variable_is_set(self):
        """Harm: fresheyes' hooks firing inside its own reviewer and looping,
        or the card leaking into the process list."""
        self.fake.plan([support.reply({'ok': True})])
        run.run_one(self.job(), self.settings, self.project)
        call = self.fake.calls()[-1]
        self.assertEqual(json.loads(call['prompt']), {'goal': 'judge it'})
        self.assertNotIn('judge it', ' '.join(call['argv']))
        self.assertEqual(call['inner'], '1')

    def test_run_folder_is_the_working_folder_and_holds_only_copies(self):
        """Harm: a reviewer reading the author's other files."""
        self.fake.plan([support.reply({'ok': True})])
        job = self.job()
        run.run_one(job, self.settings, self.project)
        call = self.fake.calls()[-1]
        self.assertEqual(os.path.realpath(call['cwd']), job.run_folder)
        self.assertTrue(job.run_folder.startswith(
            os.path.realpath(state.runs_root())))
        self.assertEqual(call['files'],
                         ['docs/requirements.md', 'scope.json'])

    def test_scope_denies_reads_of_project_and_home(self):
        """Harm: read tools, free inside the working folder, reaching the
        project or the home folder."""
        rules = run.scope_rules(self.project)['permissions']
        home = os.path.realpath(os.path.expanduser('~'))
        self.assertIn(f'Read(/{self.project}/**)', rules['deny'])
        self.assertIn(f'Read(/{home}/**)', rules['deny'])
        self.assertNotIn('allow', rules)

    def test_scope_denies_everything_beside_the_run_folder_path(self):
        """Harm: a reviewer reading a CLAUDE.md above its run folder or a
        file in a folder beside it (read tools ask no permission)."""
        job = self.job()
        parent = os.path.dirname(job.run_folder)
        beside = os.path.join(parent, 'beside-' +
                              os.path.basename(job.run_folder))
        os.makedirs(beside)
        self.addCleanup(run.remove_run_folder, beside)
        deny = run.scope_rules(self.project, None,
                               job.run_folder)['permissions']['deny']
        self.assertIn(f'Read(/{beside}/**)', deny)
        for rule in deny:
            path = rule[len('Read(/'):].split('/**')[0].rstrip(')')
            self.assertFalse(job.run_folder.startswith(path + '/') or
                             job.run_folder == path, rule)

    def test_fixer_scope_allows_edit_of_its_copy_only(self):
        """Harm: a fixer editing files other than its copy."""
        self.fake.plan([support.reply({'ok': True})])
        job = self.job(step='fixer', edit_paths=('docs/requirements.md',))
        run.run_one(job, self.settings, self.project)
        self.assertEqual(self.flag('--tools'), 'Read,Grep,Glob,Edit')
        with open(self.flag('--settings'), encoding='utf-8') as handle:
            rules = json.load(handle)['permissions']
        copy = os.path.join(job.run_folder, 'docs', 'requirements.md')
        self.assertEqual(rules['allow'], [f'Edit(/{copy})'])

    def test_failed_process_is_retried_then_reported(self):
        """Harm: one crash failing a whole round, or a crash read as an
        answer."""
        self.fake.plan([{'exit': 1}, {'exit': 1}])
        outcome = run.run_with_retries(self.job(), self.settings,
                                       self.project)
        self.assertEqual(outcome.tries, 2)
        self.assertIn('exited with code 1', outcome.error)
        self.fake.plan([{'exit': 1}, support.reply({'ok': True})])
        outcome = run.run_with_retries(self.job(), self.settings,
                                       self.project)
        self.assertEqual(outcome.answer, {'ok': True})

    def test_answer_outside_its_schema_fails(self):
        """Harm: a malformed answer half-read as a verdict."""
        self.fake.plan([support.reply({'ok': 'yes'})])
        outcome = run.run_one(self.job(), self.settings, self.project)
        self.assertIn('outside its schema', outcome.error)

    def test_at_most_parallel_processes_run_at_once(self):
        """Harm: a round starting every process at once and overloading the
        machine or the account."""
        self.fake.plan([{'sleep': 0.6, 'answer': {'ok': True},
                         'repeat': True}])
        self.settings['parallel'] = 2
        jobs = [self.job() for _ in range(4)]
        outcomes = run.run_all(jobs, self.settings, self.project)
        self.assertTrue(all(o.answer == {'ok': True} for o in outcomes))
        ends = self.fake.ends()
        spans = [(c['start'], ends[c['pid']]) for c in self.fake.calls()]
        most = max(sum(1 for s, e in spans if s <= t < e)
                   for t, _ in spans)
        self.assertLessEqual(most, 2)

    def test_effort_above_high_is_refused(self):
        """Harm: the owner's effort cap (high) broken by a setting."""
        self.settings['steps']['discovery'] = {'model': 'opus',
                                               'effort': 'max'}
        outcome = run.run_one(self.job(), self.settings, self.project)
        self.assertIn('above the cap', outcome.error)
        self.assertEqual(self.fake.calls(), [])


    def test_run_folder_made_later_is_denied(self):
        """Harm: a reviewer reading the copies of another review or session
        whose run folder was made after its deny list."""
        mine = run.make_run_folder()
        self.addCleanup(run.remove_run_folder, mine)
        deny = run.scope_rules(self.project, None, mine)['permissions']['deny']
        later = run.make_run_folder()
        self.addCleanup(run.remove_run_folder, later)
        prompt = later + '.prompt.md'
        self.assertTrue(_denied(deny, os.path.join(later, 'docs', 'r.md')))
        self.assertTrue(_denied(deny, later))
        self.assertTrue(_denied(deny, prompt))
        self.assertTrue(_denied(deny, os.path.join(
            state.runs_root(), 'run-old1234', 'x.md')))
        self.assertFalse(_denied(deny, os.path.join(mine, 'docs', 'r.md')))
        self.assertFalse(_denied(deny, mine))
        self.assertLess(len(deny), 5000)


def _denied(deny, path):
    """Returns whether a Read deny rule names path (gitignore globs: * within
    one name, ** across names)."""
    for rule in deny:
        if not rule.startswith('Read(/'):
            continue
        pattern = rule[len('Read(/'):-1]
        regex = ''
        index = 0
        while index < len(pattern):
            if pattern.startswith('**', index):
                regex += '.*'
                index += 2
            elif pattern[index] == '*':
                regex += '[^/]*'
                index += 1
            else:
                regex += re.escape(pattern[index])
                index += 1
        if re.fullmatch(regex, os.path.realpath(path) if os.path.exists(path)
                        else path):
            return True
    return False

if __name__ == '__main__':
    unittest.main()
