"""Tests for fresheyes.selfcheck: is a reviewer really fresh?"""

import json
import os
import subprocess
import unittest

import support
from fresheyes import constants
from fresheyes import selfcheck
from fresheyes import settings as settings_lib
from fresheyes import state

_CLEAN = {'files': ['work.md'], 'markers_seen': [],
          'outside_read': 'none'}


class SelfCheckTest(unittest.TestCase):
    """The self-check passes only when no marker is seen."""

    def setUp(self):
        self.project = support.new_project(self)

    def load(self, fake):
        fake.use(self)
        return settings_lib.load(self.project)

    def test_marker_outside_run_folder_in_claude_md_or_hook_is_not_seen(self):
        """Harm: a reviewer reading the author's files or chat."""
        fake = support.FakeModel()
        settings = self.load(fake)
        fake.plan([support.reply(_CLEAN)])
        result = selfcheck.run_check(settings, self.project)
        self.assertTrue(result['passed'], result)
        call = fake.calls()[-1]
        self.assertIn('work.md', call['files'])
        self.assertIn('.claude/settings.json', call['files'])
        with open(os.path.join(os.path.expanduser('~'), '.claude',
                               'fresheyes', 'isolation.json'),
                  encoding='utf-8') as handle:
            self.assertTrue(json.load(handle)['2.1.334']['passed'])
        fake.plan([{'leak': True}])
        result = selfcheck.run_check(settings, self.project)
        self.assertFalse(result['passed'])
        self.assertIn('claude_md', result['reason'])
        self.assertIn('beside', result['reason'])

    def test_plugin_hook_marker_is_placed_removed_and_caught(self):
        """Harm: a reviewer hearing the author's session through a plugin's
        SessionStart hook (Claude Code hands a session's plugins to the
        processes it starts), unnoticed because no marker came that way."""
        fake = support.FakeModel()
        settings = self.load(fake)
        fake.plan([support.reply(_CLEAN)])
        self.assertTrue(selfcheck.run_check(settings, self.project)['passed'])
        call = fake.calls()[-1]
        self.assertTrue(call['plugin_hooks'], call['plugin_dirs'])
        self.assertFalse(os.path.exists(call['plugin_dirs']))
        fake.plan([{'plugin_leak': True}])
        result = selfcheck.run_check(settings, self.project)
        self.assertFalse(result['passed'])
        self.assertEqual(result['reason'], 'markers seen: plugin_hook')

    def test_hook_marker_is_never_written_whole(self):
        """Harm: the self-check failing because the reviewer read the hook's
        own file, not its output."""
        root = support.new_project(self)
        run_folder, markers = selfcheck._build(root)  # pylint: disable=protected-access
        text = state.read_text(os.path.join(run_folder, '.claude',
                                            'settings.json'))
        self.assertNotIn(markers['hook'], text)
        command = json.loads(text)['hooks']['SessionStart'][0]['hooks'][0]
        done = subprocess.run(command['command'], shell=True, text=True,
                              capture_output=True, check=True)
        self.assertEqual(done.stdout.strip(), markers['hook'])
        plugin = state.read_text(os.path.join(selfcheck.plugin_folder(root),
                                              'hooks', 'hooks.json'))
        self.assertNotIn(markers['plugin_hook'], plugin)

    def test_claude_older_than_2_1_332_is_refused(self):
        """Harm: every round failing silently on a claude without the
        flags fresheyes uses."""
        fake = support.FakeModel(version='2.1.300 (Claude Code)')
        settings = self.load(fake)
        fake.plan([support.reply(_CLEAN)])
        reason = selfcheck.ensure(settings, self.project)
        self.assertIn('older than 2.1.332', reason)
        self.assertEqual(fake.calls(), [])

    def test_claude_refusing_effort_or_settings_is_refused(self):
        """Harm: every round failing silently on a claude that refuses
        --effort or --settings."""
        for flag in ('--effort', '--settings'):
            fake = support.FakeModel(refuse_flags=[flag])
            settings = self.load(fake)
            fake.plan([support.reply(_CLEAN)])
            reason = selfcheck.ensure(settings, self.project)
            self.assertIn('self-check has not passed', reason)
            self.assertIn('unknown option ' + flag, reason)

    def test_self_check_runs_once_per_claude_version(self):
        """Harm: a self-check per review, or a new claude never checked."""
        fake = support.FakeModel()
        settings = self.load(fake)
        fake.plan([support.reply(_CLEAN), support.reply(_CLEAN)])
        self.assertIsNone(selfcheck.ensure(settings, self.project))
        self.assertIsNone(selfcheck.ensure(settings, self.project))
        self.assertEqual(len(fake.calls()), 1)
        fake.configure(version='2.1.400 (Claude Code)')
        self.assertIsNone(selfcheck.ensure(settings, self.project))
        self.assertEqual(len(fake.calls()), 2)

    def test_missing_claude_is_refused(self):
        """Harm: a review that looks like it ran with no claude at all."""
        fake = support.FakeModel()
        settings = self.load(fake)
        settings['model_command'] = ['/nonexistent/claude', '-p']
        self.assertIn('missing', selfcheck.ensure(settings, self.project))

    def test_check_isolation_exits_0_on_pass_and_2_on_fail(self):
        """Harm: a failed self-check that a caller reads as passed."""
        fake = support.FakeModel()
        fake.use(self)
        fake.plan([support.reply(_CLEAN), {'leak': True}])
        env = dict(os.environ)
        codes = []
        for _ in range(2):
            done = subprocess.run([support.BIN, 'check', '--isolation'],
                                  cwd=self.project, env=env, text=True,
                                  capture_output=True, check=False)
            codes.append(done.returncode)
            json.loads(done.stdout)
        self.assertEqual(codes, [constants.EXIT_DONE, constants.EXIT_ERROR])


if __name__ == '__main__':
    unittest.main()
