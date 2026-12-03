"""v0.4.1: fresheyes add-kind (spec.md, Adding a kind)."""

import json
import os
import subprocess
import unittest

import scenario
from scenario import clean
import support
from fresheyes import add_kind
from fresheyes import constants
from fresheyes import controller
from fresheyes import kinds
from fresheyes import settings as settings_lib
from fresheyes import store as store_lib

NOTE = 'notes/today.md'


def _user_layer(*parts):
    return os.path.join(os.path.expanduser('~'), '.claude', 'fresheyes',
                        *parts)


class AddKindTest(unittest.TestCase):
    """A kind of review added by one command, checked before it is kept."""

    def test_the_command_writes_a_kind_and_its_checklist(self):
        """Harm: the person told a kind was added that no review uses."""
        s = scenario.Scenario(self)
        done = subprocess.run(
            [support.BIN, 'add-kind', '--name', 'notes', '--paths',
             'notes/*.md', '--check', 'Is every fact sourced?', '--check',
             'Is each note dated?'], cwd=s.project, env=dict(os.environ),
            capture_output=True, text=True, check=False)
        out = json.loads(done.stdout)
        self.assertEqual((done.returncode, out['ok']), (0, True), out)
        every = kinds.kinds(settings_lib.load(s.project))
        self.assertEqual(every['notes']['paths'], ['notes/*.md'])
        with open(_user_layer('perspectives', 'notes.md'),
                  encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('- notes.1: Is every fact sourced?', text)
        self.assertIn('- notes.2: Is each note dated?', text)

    def test_project_writes_to_the_projects_layer(self):
        """Harm: a project's kind landing in every project."""
        s = scenario.Scenario(self)
        out, code = add_kind.add(s.project, 'notes', ['notes/*.md'],
                                 ['Is every fact sourced?'], project=True)
        self.assertEqual(code, constants.EXIT_DONE, out)
        self.assertTrue(os.path.isfile(os.path.join(
            s.project, '.claude', 'fresheyes', 'kinds', 'notes.json')))
        self.assertFalse(os.path.exists(_user_layer('kinds', 'notes.json')))

    def test_a_taken_name_is_refused(self):
        """Harm: a shipped kind replaced by accident."""
        s = scenario.Scenario(self)
        out, code = add_kind.add(s.project, 'requirements', ['x/*.md'],
                                 ['Is it right?'])
        self.assertEqual(code, constants.EXIT_ERROR)
        self.assertEqual(out['problems'],
                         ['the name requirements is taken; choose another'])

    def test_a_failing_check_leaves_nothing_written(self):
        """Harm: a broken kind left behind that fails every later review."""
        s = scenario.Scenario(self)
        out, code = add_kind.add(s.project, 'docs', ['docs/*.md'],
                                 ['Is it clear?'])
        self.assertEqual(code, constants.EXIT_ERROR)
        self.assertEqual(out['problems'],
                         ['docs/requirements.md matches two kinds: docs, '
                          'requirements'])
        self.assertFalse(os.path.exists(_user_layer('kinds', 'docs.json')))
        self.assertFalse(os.path.exists(_user_layer('perspectives',
                                                    'docs.md')))

    def test_a_review_of_a_matching_file_uses_the_new_checklist(self):
        """Harm: the person's checks never asked."""
        s = scenario.Scenario(self)
        add_kind.add(s.project, 'notes', ['notes/*.md'],
                     ['Is every fact sourced?'])
        s.write('# Today\n\nThe sky is green.\n', NOTE)
        s.fake.plan([clean('intent'), clean('notes')])
        out, _ = controller.review(s.project, NOTE, None, cwd=s.project,
                                   transcript=s.transcript)
        self.assertEqual(out['state'], 'passed')
        cycle = store_lib.Store(s.project, NOTE).latest()
        self.assertEqual((cycle['kind'], cycle['perspectives']),
                         ('notes', ['intent', 'notes']))
        self.assertIn('notes.1', cycle['pass_bar']['items'])


if __name__ == '__main__':
    unittest.main()
