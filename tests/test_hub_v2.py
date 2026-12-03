"""v0.2 phase 4: the new userConfig fields reach the settings."""

import os
import shutil
import subprocess
import unittest

import scenario
import support  # noqa: F401  pylint: disable=unused-import
from fresheyes import constants
from fresheyes import hook_session_start
from fresheyes import settings as settings_lib

_VALUES = {'default_level': ('strong', 'strong'),
           'confirm_level': ('person', 'person'),
           'guide': ('false', False),
           'ask_on_subagent': ('note', 'note'),
           'report_every_days': ('14', 14),
           'missed_window_days': ('30', 30)}


class UserConfigTest(unittest.TestCase):
    """Each v0.2 switch on the hub changes the settings a review reads."""

    def test_every_new_userconfig_field_reaches_the_settings(self):
        """Harm: a switch on the hub that does nothing."""
        s = scenario.Scenario(self)
        before = settings_lib.load(s.project)
        env = {constants.OPTION_PREFIX + name.upper(): raw
               for name, (raw, _) in _VALUES.items()}
        env['HOME'] = os.path.expanduser('~')
        hook_session_start.main(env, '{}')
        after = settings_lib.load(s.project)
        for name, (_, value) in _VALUES.items():
            self.assertNotEqual(before[name], value, name)
            self.assertEqual(after[name], value, name)



class HubTabMatcherTest(unittest.TestCase):
    """The tab's render hook hears the pane the real hub opened.

    The live engine sets `e.plugin` to mods-hub on the hub's pane, and a
    matcher that leaves `plugin` out hears only fresheyes' own panes; the
    plugin test kit does not set it, so only the validator shows it.
    """

    def test_the_pane_hook_names_a_plugin(self):
        """Harm: an empty fresheyes tab under the real plugboard hub."""
        claude = shutil.which('claude', path=support.REAL_ENVIRON.get('PATH'))
        if claude is None:
            self.skipTest('claude is not installed')
        out = subprocess.run([claude, 'plugin', 'validate', support.REPO_ROOT],
                             env=support.REAL_ENVIRON, capture_output=True,
                             text=True, timeout=120, check=False).stdout
        hooks = [line for line in out.splitlines()
                 if 'hub.tsx hooks:' in line]
        self.assertEqual(len(hooks), 1, out)
        self.assertIn("ui.render{plugin=*, component=Pane, "
                      "requestId=claude-mods}", hooks[0])
        self.assertNotIn('default matcher key: plugin', hooks[0])


if __name__ == '__main__':
    unittest.main()
