"""Tests for fresheyes.state: the state folder, target names, the lock."""

import os
import subprocess
import sys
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

    def test_lock_being_written_is_not_taken(self):
        """Harm: two reviews of one target at once, when a second reads the
        first's lock before its pid is in it (an empty lock read as pid 0)."""
        folder = os.path.join(self.project, 't')
        path = state.take_lock(folder)
        self.addCleanup(state.free_lock, path)
        with open(path, 'w', encoding='utf-8'):
            pass  # empty, as between the take and the pid
        self.assertIsNone(state.take_lock(folder))

    def test_stale_lock_is_taken_by_one_process_only(self):
        """Harm: two reviews of one target at once, both taking the lock a
        crashed run left."""
        folder = os.path.join(self.project, 't')
        gone = subprocess.Popen(['true'])
        gone.wait()
        state.write_text(os.path.join(folder, 'lock'), str(gone.pid))
        script = ('import sys, time; from fresheyes import state; '
                  'path = state.take_lock(sys.argv[1]); '
                  'print("took" if path else "refused", flush=True); '
                  'time.sleep(1.5); state.free_lock(path)')
        env = dict(os.environ, PYTHONPATH=support.REPO_ROOT)
        racers = [subprocess.Popen([sys.executable, '-c', script, folder],
                                   stdout=subprocess.PIPE, text=True,
                                   env=env) for _ in range(8)]
        said = [racer.communicate()[0].strip() for racer in racers]
        self.assertEqual(said.count('took'), 1, said)


if __name__ == '__main__':
    unittest.main()
