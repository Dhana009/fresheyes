"""v0.4.1: the command, the skill and the guide tell the agent what is new
(plan step 6)."""

import os
import unittest

import support


def _read(*parts):
    with open(os.path.join(support.REPO_ROOT, *parts),
              encoding='utf-8') as handle:
        return ' '.join(handle.read().split())


def _both():
    return (_read('commands', 'fresheyes.md'),
            _read('skills', 'fresheyes', 'SKILL.md'))


class TextsTest(unittest.TestCase):
    """What the agent reads names each new choice."""

    def test_command_and_skill_say_how_to_add_a_kind_after_asking(self):
        """Harm: the person asked to edit files to add a kind."""
        for text in _both():
            self.assertIn('one question at a time', text)
            self.assertIn('add-kind --name', text)
            self.assertIn('Never write kind or checklist files yourself',
                          text)

    def test_command_and_skill_say_how_to_choose_model_and_effort(self):
        """Harm: the agent never using the choice it was given."""
        for text in _both():
            self.assertIn('--model ROLE=MODEL', text)
            self.assertIn('--effort ROLE=EFFORT', text)
            self.assertIn('again within it', text)

    def test_command_and_skill_say_when_the_level_waits_for_the_person(self):
        """Harm: the agent asking about the level the person left to it,
        or not telling the person a review waits for their level."""
        for text in _both():
            self.assertIn('`agent` (the default) your level runs', text)
            self.assertIn('fresheyes rule <id> cycle level <level>', text)

    def test_the_guide_names_add_kind_and_the_model_choice(self):
        """Harm: agents in every session never learning what is new."""
        text = _read('defaults', 'guide.md')
        self.assertIn('add-kind', text)
        self.assertIn('--model reviewers=', text)


if __name__ == '__main__':
    unittest.main()
