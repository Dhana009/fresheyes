"""Tests for fresheyes.state: the state folder, target names, the lock."""

import os
import subprocess
import unittest

import support
from fresheyes import state


class StateTest(unittest.TestCase):
    """state.py writes only where spec.md says."""

    def setUp(self):
        self.project = support.new_project(self)

    def test_state_folder_is_kept_out_of_git(self):
        """Harm: full copies of the work committed by accident."""
        state.ensure_state_root(self.project)
        subprocess.run(['git', 'init', '-q'], cwd=self.project, check=True)
        state.write_text(os.path.join(self.project, '.fresheyes', 'targets',
                                      'a', 'list.json'), '{}')
        done = subprocess.run(['git', 'status', '--porcelain',
                               '--untracked-files=all'],
                              cwd=self.project, text=True,
                              capture_output=True, check=True)
        self.assertEqual(done.stdout, '')

    def test_target_folder_names_the_path_with_double_underscores(self):
        """Harm: two targets sharing one folder, or a folder per depth."""
        folder = state.target_dir(self.project, 'docs/req/requirements.md')
        self.assertEqual(os.path.basename(folder),
                         'docs__req__requirements.md')

    def test_target_outside_the_project_is_refused(self):
        """Harm: fresheyes writing state for a file outside the project."""
        for name in ('../x.md', '/etc/passwd', ''):
            with self.assertRaises(ValueError):
                state.target_dir(self.project, name)

    def test_lock_held_by_a_live_process_is_refused_and_a_dead_one_freed(self):
        """Harm: two reviews of one target at once, or a target locked for
        ever by a crashed run."""
        folder = os.path.join(self.project, 't')
        sleeper = subprocess.Popen(['sleep', '30'])
        self.addCleanup(sleeper.kill)
        state.write_text(os.path.join(folder, 'lock'), str(sleeper.pid))
        self.assertIsNone(state.take_lock(folder))
        sleeper.kill()
        sleeper.wait()
        path = state.take_lock(folder)
        self.assertIsNotNone(path)
        self.assertEqual(state.read_text(path), str(os.getpid()))
        state.free_lock(path)
        self.assertFalse(os.path.exists(path))


if __name__ == '__main__':
    unittest.main()
