"""Tests for the hub's values (userConfig) reaching fresheyes."""

import json
import os
import subprocess
import sys
import unittest

import support
from fresheyes import constants
from fresheyes import hook_session_start
from fresheyes import settings as settings_lib
from fresheyes import userconfig

_CLEAN = {'files': [], 'markers_seen': [], 'outside_read': 'none'}


def _option(name):
    return constants.OPTION_PREFIX + name.upper()


class HubValuesTest(unittest.TestCase):
    """A value set in /config reaches bin/fresheyes run by the session."""

    def setUp(self):
        self.project = support.new_project(self)

    def run_hook(self, extra):
        env = support.clean_environ()
        env.update(extra)
        subprocess.run([sys.executable, '-m', 'fresheyes.hook_session_start'],
                       input='{}', text=True, env=env, cwd=support.REPO_ROOT,
                       check=True)

    def test_userconfig_value_set_in_config_reaches_bin_fresheyes(self):
        """Harm: a hub switch that changes nothing."""
        fake = support.FakeModel()
        fake.use(self)
        fake.plan([support.reply(_CLEAN)])
        self.run_hook({_option('max_turns'): '7',
                       _option('discovery_model'): 'opus'})
        env = support.clean_environ()
        done = subprocess.run([support.BIN, 'check', '--isolation'],
                              cwd=self.project, env=env, text=True,
                              capture_output=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout)
        argv = fake.calls()[-1]['argv']
        self.assertEqual(argv[argv.index('--max-turns') + 1], '7')
        self.assertEqual(argv[argv.index('--model') + 1], 'opus')

    def test_field_equal_to_its_default_is_read_as_unset(self):
        """Harm: the hub's layer resetting a value another layer set."""
        values = userconfig.from_environ({_option('round_cap'): '3',
                                          _option('fixer'): 'author',
                                          _option('auto_review'): 'true'})
        self.assertEqual(values, {'fixer': 'author'})

    def test_unreadable_value_is_ignored(self):
        """Harm: a typo in /config turning a setting into nonsense."""
        values = userconfig.from_environ({_option('round_cap'): 'three',
                                          _option('fixer'): 'someone'})
        self.assertEqual(values, {})

    def test_hub_layer_cannot_set_effort_above_high(self):
        """Harm: the hub breaking the owner's effort cap."""
        values = userconfig.from_environ({_option('fixer_effort'): 'max'})
        self.assertEqual(values, {})

    def test_user_settings_win_over_the_hub(self):
        """Harm: the hub overriding what the person wrote in their own
        settings file."""
        home = os.path.expanduser('~')
        self.run_hook({_option('round_cap'): '5', 'HOME': home})
        support.write_user_settings(home, {'model_command':
                                           support.BLOCKED_MODEL,
                                           'round_cap': 4})
        self.assertEqual(settings_lib.load(self.project)['round_cap'], 4)

    def test_hooks_exit_at_once_inside_a_fresheyes_process(self):
        """Harm: fresheyes' hooks running inside its own reviewers."""
        path = os.path.join(os.path.expanduser('~'), '.claude', 'fresheyes',
                            'front-door.json')
        if os.path.exists(path):
            os.remove(path)
        env = {constants.INNER_ENV: '1', 'HOME': os.path.expanduser('~')}
        self.assertEqual(hook_session_start.main(env), ('', 0))
        self.assertFalse(os.path.exists(path))

    def test_session_start_writes_the_front_door(self):
        """Harm: other plugins unable to find fresheyes."""
        self.assertEqual(hook_session_start.main({})[1], 0)
        path = os.path.join(os.path.expanduser('~'), '.claude', 'fresheyes',
                            'front-door.json')
        with open(path, encoding='utf-8') as handle:
            door = json.load(handle)
        with open(os.path.join(support.REPO_ROOT, '.claude-plugin',
                               'plugin.json'), encoding='utf-8') as handle:
            version = json.load(handle)['version']
        self.assertEqual(door, {'bin': support.BIN, 'version': version})


if __name__ == '__main__':
    unittest.main()
