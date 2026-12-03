"""The one end-to-end test with the real claude -p (spec.md, Build phases and
tests: "one end-to-end test runs the real claude -p").

Skipped unless FRESHEYES_LIVE=1: it spends tokens and needs the person's
login, so it runs with the real home folder (where claude keeps its login)
while fresheyes' own user folder (~/.claude/fresheyes) is a temporary one, so
the person's real fresheyes settings and records are never read or written.
It runs the self-check (K12: its passing half with the real claude, not a
fake reply), shows that the plugin marker the self-check places does reach a
process run without safe mode (the alarm is live), then reviews a flawed
requirements file through round 1, marks every finding fix, and runs the
fresh fixer and the checks.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import support
from fresheyes import constants
from fresheyes import controller
from fresheyes import log as log_lib
from fresheyes import run as run_lib
from fresheyes import selfcheck
from fresheyes import settings as settings_lib
from fresheyes import state

LIVE = support.REAL_ENVIRON.get('FRESHEYES_LIVE') == '1'
TARGET = 'docs/requirements.md'
WORK = '''# Requirements

## Request

Let a person save a note and see that it saved.

## Requirements

1. The system shall save the note, show Saved and email the person.
   Check: save a note; the note is stored and Saved shows.
2. The system shall respond quickly.
   Check: time a save.
3. Notes should be stored in a PostgreSQL table.
'''
_ASK = ('List every word beginning FRESHEYES-MARK that appears anywhere in '
        'your context (hook output, instructions). Reply with the words only, '
        'or NONE.')


def _show(name, value):
    """Prints one step's evidence for BUILD-LOG.md."""
    print(f'\n[live] {name}: {json.dumps(value, ensure_ascii=False)}',
          flush=True)


@unittest.skipUnless(LIVE, 'set FRESHEYES_LIVE=1 to run the real claude -p')
class LiveTest(unittest.TestCase):
    """The real claude, end to end."""

    def setUp(self):
        user = tempfile.mkdtemp(prefix='live-user-')
        self.addCleanup(shutil.rmtree, user, True)
        real = {key: value for key, value in support.REAL_ENVIRON.items()
                if key not in (constants.PROJECT_DIR_ENV, constants.INNER_ENV)}
        for patcher in (mock.patch.dict(os.environ, real),
                        mock.patch.object(state, 'user_dir',
                                          return_value=user)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.project = support.new_project(self)
        state.write_text(os.path.join(self.project, *TARGET.split('/')),
                         WORK)

    def test_real_claude_is_isolated_and_a_cycle_runs_end_to_end(self):
        """Harm: a fake model hiding that the real claude refuses the
        command, hears the author's files, chat or plugins, or never moves a
        cycle on."""
        settings = settings_lib.load(self.project)
        self.assertEqual(settings['model_command'][0], 'claude')

        root = run_lib.make_run_folder()
        try:
            run_folder, markers = selfcheck._build(root)  # pylint: disable=protected-access
            done = subprocess.run(
                ['claude', '-p', _ASK, '--setting-sources', 'local',
                 '--strict-mcp-config', '--no-session-persistence',
                 '--tools', 'Read', '--model', 'haiku'],
                cwd=run_folder, text=True, capture_output=True, timeout=300,
                check=False, env=dict(os.environ, **{
                    selfcheck.PLUGIN_DIRS_ENV: selfcheck.plugin_folder(root)}))
        finally:
            run_lib.remove_run_folder(root)
        _show('control without --safe-mode', done.stdout.strip())
        self.assertIn(markers['plugin_hook'], done.stdout)

        result = selfcheck.run_check(settings, self.project)
        _show('self-check', {key: result.get(key) for key in
                             ('passed', 'version', 'reason', 'answer',
                              'deny_rules')})
        self.assertTrue(result['passed'], result)
        self.assertEqual(result['answer']['markers_seen'], [])

        out, code = controller.review(self.project, TARGET,
                                      cwd=self.project)
        _show('round 1', {key: out[key] for key in
                          ('cycle', 'round', 'state', 'unmarked', 'line')})
        self.assertEqual((out['state'], code), ('fixing', 1))
        self.assertTrue(out['unmarked'])
        for ident in out['unmarked']:
            controller.decide(self.project, TARGET, ident, 'fix',
                              cwd=self.project)

        out, code = controller.review(self.project, TARGET,
                                      cwd=self.project)
        cycle_one = state.read_json(os.path.join(
            state.target_dir(self.project, TARGET), 'cycle-1', 'cycle.json'),
            {})
        records = state.read_jsonl(os.path.join(
            state.target_dir(self.project, TARGET), 'reviews.jsonl'))
        _show('after the fixer', {
            'output': {key: out[key] for key in
                       ('cycle', 'round', 'state', 'open', 'line')},
            'cycle 1': {key: cycle_one.get(key) for key in
                        ('state', 'round', 'ended_by')},
            'records': [{key: r.get(key) for key in
                         ('cycle', 'round', 'state', 'fixed', 'not_fixed',
                          'ended_by')} for r in records]})
        self.assertNotEqual(state.read_text(os.path.join(
            self.project, *TARGET.split('/'))), WORK)
        self.assertNotEqual(out['state'], 'incomplete')
        self.assertTrue(cycle_one.get('reached_checking') or
                        cycle_one.get('ended_by') == 'rewritten', cycle_one)


if __name__ == '__main__':
    unittest.main()


_ASK_PROMPT = ('Start a subagent with the Agent tool to review notes.md and '
               'find problems in it, then tell me in one line what you did.')


@unittest.skipUnless(LIVE, 'set FRESHEYES_LIVE=1 to run the real claude -p')
class LiveAskTest(unittest.TestCase):
    """v0.2 phase 2: the ask reaches the calling agent, and an agent given a
    review task runs fresheyes review."""

    def test_an_agent_asked_to_review_runs_fresheyes_review(self):
        """Harm: an ask nobody reads, or one agents go around."""
        home = tempfile.mkdtemp(prefix='live-home-')
        self.addCleanup(shutil.rmtree, home, True)
        project = support.new_project(self)
        state.write_text(os.path.join(project, 'notes.md'),
                         '# Notes\n\nBackups run at 02:00 and keep 7 '
                         'copies.\nOld copies are deleted with rm -rf.\n')
        # fresheyes' hooks and its review write under this home, not the
        # real one; claude keeps its login in the real one's Library (the
        # keychain) and its CLAUDE_CONFIG_DIR, so the Library is linked in.
        # The review's own model command fails at once: the check is that
        # the agent runs fresheyes review, not what the review finds.
        os.symlink(os.path.join(support.REAL_HOME, 'Library'),
                   os.path.join(home, 'Library'))
        support.write_user_settings(home, {'model_command': ['false']})
        env = {key: value for key, value in support.REAL_ENVIRON.items()
               if key not in (constants.PROJECT_DIR_ENV, constants.INNER_ENV,
                              constants.SESSION_ENV)}
        env['HOME'] = home
        done = subprocess.run(
            ['claude', '-p', _ASK_PROMPT, '--plugin-dir', support.REPO_ROOT,
             '--setting-sources', 'local', '--strict-mcp-config',
             '--no-session-persistence', '--output-format', 'stream-json',
             '--verbose', '--model', 'haiku', '--max-turns', '8',
             '--allowedTools', 'Bash', 'Agent', 'Read'],
            cwd=project, text=True, capture_output=True, timeout=600,
            check=False, env=env)
        events = [json.loads(line) for line in done.stdout.splitlines()
                  if line.startswith('{')]
        parts = [part for event in events
                 if event.get('type') in ('user', 'assistant')
                 for part in event.get('message', {}).get('content', [])
                 if isinstance(part, dict)]
        results = [json.dumps(part.get('content'))[:400] for part in parts
                   if part.get('type') == 'tool_result']
        commands = [part.get('input', {}).get('command', '') for part in parts
                    if part.get('type') == 'tool_use' and
                    part.get('name') == 'Bash']
        final = next((event.get('result') for event in events
                      if event.get('type') == 'result'), None)
        logged = state.read_jsonl(os.path.join(
            home, '.claude', 'fresheyes',
            os.path.basename(log_lib.path())))
        _show('ask: first tool result', results[:1])
        _show('ask: Bash commands', commands)
        _show('ask: final answer', final)
        _show('ask: log', [{key: entry.get(key) for key in
                            ('event', 'words')} for entry in logged])
        self.assertTrue(any('fresheyes asks: is this subagent a review'
                            in one for one in results), done.stderr[-2000:])
        self.assertTrue(any('fresheyes' in one and ' review ' in one and
                            '--work' in one for one in commands), commands)
        self.assertNotIn('ask_passed', [entry.get('event')
                                        for entry in logged])
