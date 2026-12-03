"""v0.2 phase 4: the new userConfig fields reach the settings."""

import os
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


if __name__ == '__main__':
    unittest.main()
