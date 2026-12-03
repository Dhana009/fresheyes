"""Phase 5: settings layers, registered plugins, check, the knowledge copy,
the size of a change after a pass, and the hub module."""

import json
import os
import re
import subprocess
import unittest

import scenario
from scenario import (clean, step, discovery, finding, fixer, fix_check,
                      break_check, mark_all, round_one_two_findings, TARGET,
                      STORE)
import support
from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_queue
from fresheyes import hook_review
from fresheyes import kinds
from fresheyes import notices
from fresheyes import queue
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import userconfig

_STANDIN_KIND = {
    'name': 'standin', 'paths': ['**/*.standin.md'], 'gate': 'plugin',
    'assumptions_from': None, 'request_from': 'Request',
    'pass_blocking': 'Major',
    'levels': {level: {'perspectives': ['intent', 'standin-check'], 'runs': 1}
               for level in ('light', 'medium', 'strong')}}
_STANDIN_PERSPECTIVE = '''---
name: standin-check
version: 1
knowledge: []
---
# Perspective: standin-check

- standin-check.titled: Does the work have a title?
'''


def _env():
    return support.clean_environ()


def _write_json(path, data):
    state.write_json(path, data)


def _project_layer(s, values):
    _write_json(os.path.join(s.project, '.claude', 'fresheyes',
                             'settings.json'), values)


def _user_file(*parts):
    return os.path.join(os.path.expanduser('~'), '.claude', 'fresheyes',
                        *parts)


class LayersTest(unittest.TestCase):
    """Plugins and the project only add; the user decides."""

    def test_a_hub_field_at_its_default_keeps_a_registered_plugin_value(self):
        """Harm: the hub silently loosening a plugin's review."""
        s = scenario.Scenario(self)
        folder = support.new_project(self)
        _write_json(os.path.join(folder, 'settings.json'), {'max_runs': 12})
        done = subprocess.run([support.BIN, 'register', folder],
                              cwd=s.project, capture_output=True, text=True,
                              check=False, env=dict(os.environ))
        self.assertEqual(done.returncode, 0, done.stdout)
        userconfig.refresh({constants.OPTION_PREFIX + 'MAX_RUNS': '9'})
        self.assertEqual(settings_lib.load(s.project)['max_runs'], 12)
        userconfig.refresh({constants.OPTION_PREFIX + 'MAX_RUNS': '5'})
        self.assertEqual(settings_lib.load(s.project)['max_runs'], 5)

    def test_a_project_setting_outside_what_it_may_set_is_ignored(self):
        """Harm: a project loosening its review."""
        s = scenario.Scenario(self)
        _project_layer(s, {'cycle_cap': 10, 'max_runs': 4,
                           'secret_patterns': ['proj-[0-9]+'],
                           'kinds': {'requirements': {
                               'pass_blocking': 'Blocker',
                               'deny_paths': ['private/**'],
                               'severities': {'Blocker': 'x', 'Major': 'y',
                                              'Nit': 'z'}}}})
        settings = settings_lib.load(s.project)
        self.assertEqual((settings['cycle_cap'], settings['max_runs']),
                         (2, 9))
        self.assertIn('proj-[0-9]+', settings['secret_patterns'])
        kind = kinds.kinds(settings)['requirements']
        self.assertEqual((kind['pass_blocking'], kind['deny_paths']),
                         ('Major', ['private/**']))
        self.assertNotIn('severities', kind)
        s.fake.plan([clean('intent'), clean('ears')])
        s.review()
        text = s.report()
        for key in ('project: cycle_cap', 'project: max_runs',
                    'kinds.requirements.pass_blocking',
                    'kinds.requirements.severities'):
            self.assertIn(key, text)

    def test_a_stand_in_plugin_kind_is_reviewed_and_cannot_replace_a_kind(
            self):
        """Harm: no way for a plugin to add its kind (G6); a plugin
        loosening a review by replacing one."""
        s = scenario.Scenario(self)
        folder = os.path.join(support.new_project(self), 'fresheyes')
        _write_json(os.path.join(folder, 'kinds', 'standin.json'),
                    _STANDIN_KIND)
        _write_json(os.path.join(folder, 'kinds', 'requirements.json'),
                    dict(_STANDIN_KIND, name='requirements',
                         paths=['nothing/*.md']))
        state.write_text(os.path.join(folder, 'perspectives',
                                      'standin-check.md'),
                         _STANDIN_PERSPECTIVE)
        state.write_text(os.path.join(folder, 'perspectives', 'ears.md'),
                         '---\nname: ears\nversion: 9\nknowledge: []\n---\n'
                         '- ears.shall: Anything goes?\n')
        subprocess.run([support.BIN, 'register', folder], cwd=s.project,
                       check=True, capture_output=True, env=dict(os.environ))
        plugins = state.read_json(_user_file('plugins.json'), {})
        self.assertEqual(plugins['layers'][0]['folder'],
                         os.path.realpath(folder))
        settings = settings_lib.load(s.project)
        every = kinds.kinds(settings)
        self.assertEqual(every['requirements']['paths'],
                         ['**/requirements*.md'])
        self.assertEqual(kinds.perspectives(settings)['ears']['version'], '1')
        name = 'docs/form.standin.md'
        s.write('# Form\n\n## Request\n\nA titled form.\n\nBody.\n', name)
        hook_queue.main(json.dumps({
            'tool_name': 'Write', 'cwd': s.project, 'tool_input': {
                'file_path': os.path.join(s.project, name)}}), _env())
        self.assertEqual(queue.targets(s.project), [])
        s.fake.plan([clean('intent'), step('standin-check', discovery({
            'standin-check.titled': [finding('Major', 'Body.', 7,
                                             file=name)]}))])
        done = subprocess.run([support.BIN, 'review', name], cwd=s.project,
                              capture_output=True, text=True, check=False,
                              env=dict(os.environ))
        out = json.loads(done.stdout)
        self.assertEqual((done.returncode, out['open']),
                         (1, ['c1-r1-standin-check-1']))
        report = state.read_text(out['report'])
        self.assertIn('kinds/requirements.json (it may add new names, not '
                      'replace requirements)', report)
        self.assertIn('perspectives/ears.md', report)

    def test_a_file_two_kinds_match_is_refused(self):
        """Harm: a project kind taking over another kind's files."""
        s = scenario.Scenario(self)
        _write_json(_user_file('kinds', 'docs.json'),
                    dict(_STANDIN_KIND, name='docs', paths=['docs/**'],
                         gate='on_request'))
        state.write_text(_user_file('perspectives', 'standin-check.md'),
                         _STANDIN_PERSPECTIVE)
        with self.assertRaises(controller.ReviewError) as caught:
            s.review()
        self.assertIn('docs, requirements', str(caught.exception))
        done = subprocess.run([support.BIN, 'check'], cwd=s.project,
                              capture_output=True, text=True, check=False,
                              env=dict(os.environ))
        out = json.loads(done.stdout)
        self.assertEqual(done.returncode, constants.EXIT_ERROR)
        self.assertIn(f'{TARGET} matches two kinds: docs, requirements',
                      out['problems'])

    def test_check_refuses_a_kind_without_intent_or_over_max_runs(self):
        """Harm: A8 unmet; a round that cannot start."""
        s = scenario.Scenario(self, max_runs=5)
        _write_json(_user_file('kinds', 'noint.json'),
                    dict(_STANDIN_KIND, name='noint', paths=['x/*.md'],
                         levels={level: {'perspectives': ['standin-check'],
                                         'runs': 1}
                                 for level in ('light', 'medium', 'strong')}))
        state.write_text(_user_file('perspectives', 'standin-check.md'),
                         _STANDIN_PERSPECTIVE)
        done = subprocess.run([support.BIN, 'check'], cwd=s.project,
                              capture_output=True, text=True, check=False,
                              env=dict(os.environ))
        problems = ' | '.join(json.loads(done.stdout)['problems'])
        self.assertEqual(done.returncode, constants.EXIT_ERROR)
        self.assertIn('kind noint: level light has no request perspective',
                      problems)
        self.assertIn('kind any: level strong needs 6 processes, more than '
                      'max_runs 5', problems)

    def test_check_refuses_two_items_with_one_id(self):
        """Harm: findings filed under the wrong item."""
        s = scenario.Scenario(self)
        state.write_text(_user_file('perspectives', 'twice.md'),
                         '---\nname: twice\nknowledge: []\n---\n'
                         '- twice.a: One?\n- twice.a: Two?\n')
        done = subprocess.run([support.BIN, 'check'], cwd=s.project,
                              capture_output=True, text=True, check=False,
                              env=dict(os.environ))
        self.assertEqual(done.returncode, constants.EXIT_ERROR)
        self.assertIn('used twice: twice.a', done.stdout)

    def test_a_kinds_own_severities_reach_its_cards_others_get_defaults(self):
        """Harm: one bar for every kind of work; a project loosening its
        bar."""
        s = scenario.Scenario(self)
        own = {'Blocker': 'B own', 'Major': 'M own', 'Nit': 'N own'}
        _write_json(_user_file('kinds', 'designs.json'),
                    dict(_STANDIN_KIND, name='designs',
                         paths=['**/design*.md'], severities=own))
        state.write_text(_user_file('perspectives', 'standin-check.md'),
                         _STANDIN_PERSPECTIVE)
        _project_layer(s, {'kinds': {'requirements': {'severities': own}}})
        s.write('# D\n\n## Request\n\nA design.\n', 'docs/design.md')
        s.fake.plan([clean('intent'), clean('standin-check'),
                     clean('intent'), clean('ears')])
        controller.review(s.project, 'docs/design.md', cwd=s.project)
        s.review()
        cards = s.cards('"goal"')
        design = [c for c in cards if 'docs/design.md' in c['goal']]
        reqs = [c for c in cards if TARGET in c['goal']]
        self.assertEqual(design[0]['pass_bar']['severities'], own)
        with open(os.path.join(support.REPO_ROOT, 'defaults',
                               'severities.json'), encoding='utf-8') as handle:
            self.assertEqual(reqs[0]['pass_bar']['severities'],
                             json.load(handle))

    def test_a_secret_is_masked_in_the_report_and_the_chat_line(self):
        """Harm: a key leaked into a report."""
        s = scenario.Scenario(self, work=scenario.WORK.replace(
            'Save a file', 'api_key = abcdef123456. Save a file'), chat=None)
        request = 'token=hunter22.md'
        s.write('Keep sk-' + 'a' * 24 + ' safe.\n', request)
        s.fake.plan([clean('intent'), clean('ears')])
        out, _ = s.review(request=request)
        text = s.report()
        self.assertNotIn('a' * 24, text)
        self.assertNotIn('hunter22', out['line'])
        self.assertIn('[masked]', out['line'])
        self.assertIn('[masked]', text)

    def test_a_one_line_edit_after_a_pass_starts_a_small_cycle(self):
        """Harm: a full rediscovery for every edit."""
        s = scenario.Scenario(self)
        s.fake.plan([clean('intent'), clean('ears')])
        s.review()
        s.write(scenario.WORK.replace('respond quickly',
                                      'respond within 2 seconds'))
        s.fake.plan([clean('intent'), step('ears', discovery({
            'ears.one-thing': [finding('Major', STORE, 9)],
            'ears.testable': [finding('Major', 'within 2 seconds', 11)]}))])
        out, _ = s.review()
        cycle = s.cycle()
        self.assertEqual((out['cycle'], cycle['changed_lines']),
                         (2, {TARGET: [11]}))
        self.assertEqual(out['open'], ['c2-r1-ears-1'])
        self.assertEqual(s.findings()[0]['location']['line'], 11)
        self.assertEqual([late['item'] for late in cycle['late']],
                         ['ears.one-thing'])

    def test_a_setting_changed_mid_cycle_waits_for_the_next_cycle(self):
        """Harm: a moving bar."""
        s = scenario.Scenario(self)
        s.fake.plan(round_one_two_findings())
        s.review()
        support.write_user_settings(s.home, {
            'model_command': s.fake.command, 'retries': 0,
            'steps': {'fixer': {'model': 'opus'},
                      'discovery': {'model': 'haiku'}}})
        mark_all(s)
        s.fake.plan([fixer(scenario.FIXED), fix_check({
            'c1-r1-ears-1': 'fixed', 'c1-r1-ears-2': 'fixed'}),
            break_check()])
        s.review()
        call = next(c for c in s.fake.calls() if scenario.FIXER in c['prompt'])
        self.assertEqual(call['argv'][call['argv'].index('--model') + 1],
                         'sonnet')
        s.write(scenario.FIXED + 'one more line\n')
        s.fake.plan([clean('intent'), clean('ears')])
        s.review()
        last = s.fake.calls()[-1]['argv']
        self.assertEqual(last[last.index('--model') + 1], 'haiku')

    def test_a_steps_model_and_effort_reach_the_command_and_max_is_refused(
            self):
        """Harm: A12 unmet; the owner's effort cap broken."""
        s = scenario.Scenario(self, steps={'discovery': {
            'model': 'opus', 'effort': 'high'}})
        s.fake.plan([clean('intent'), clean('ears')])
        s.review()
        argv = s.fake.calls()[-1]['argv']
        self.assertEqual((argv[argv.index('--model') + 1],
                          argv[argv.index('--effort') + 1]), ('opus', 'high'))
        capped = scenario.Scenario(self, steps={'fixer': {'effort': 'max'}})
        with self.assertRaises(controller.ReviewError) as caught:
            capped.review()
        self.assertIn('above the cap', str(caught.exception))
        self.assertEqual(capped.fake.calls(), [])


class HubTest(unittest.TestCase):
    """fresheyes works alone, and plugs into plugboard's hub."""

    def test_the_hub_shows_exactly_the_four_switches_a_person_decides(self):
        """Harm: internals a person cannot judge back on the hub, or a
        switch the hub cannot draw."""
        with open(os.path.join(support.REPO_ROOT, '.claude-plugin',
                               'plugin.json'), encoding='utf-8') as handle:
            fields = json.load(handle)['userConfig']
        defaults = settings_lib.defaults()
        self.assertEqual(sorted(fields), ['auto_review', 'confirm_level',
                                          'max_effort', 'max_model'])
        self.assertEqual({name: (field['options'], field['default'])
                          for name, field in fields.items()},
                         {'auto_review': (['on', 'ask', 'off'], 'ask'),
                          'confirm_level': (['agent', 'person'], 'agent'),
                          'max_model': (['haiku', 'sonnet', 'opus'], 'opus'),
                          'max_effort': (['low', 'medium', 'high'], 'high')})
        for name, field in fields.items():
            self.assertEqual(field['type'], 'string', name)
            self.assertTrue(field.get('title') and field.get('description'))
            self.assertEqual(field['default'], defaults[name], name)

    def test_a_value_set_on_a_removed_hub_field_is_still_read(self):
        """Harm: a person's v0.4.0 hub choice silently dropped by the
        update."""
        s = scenario.Scenario(self)
        userconfig.refresh({constants.OPTION_PREFIX + 'DISCOVERY_MODEL':
                            'haiku',
                            constants.OPTION_PREFIX + 'MAX_TURNS': '7'})
        userconfig.refresh({})
        loaded = settings_lib.load(s.project)
        self.assertEqual((loaded['steps']['discovery']['model'],
                          loaded['max_turns']), ('haiku', 7))

    def test_v040_hub_auto_review_true_reads_as_unset_and_false_as_off(self):
        """Harm: v0.4.0's saved default keeping reviews unasked after the
        update, or a person's 'off' lost."""
        self.assertEqual(userconfig.from_environ(
            {constants.OPTION_PREFIX + 'AUTO_REVIEW': 'true'}), {})
        self.assertEqual(userconfig.from_environ(
            {constants.OPTION_PREFIX + 'AUTO_REVIEW': 'false'}),
            {'auto_review': 'off'})

    def test_auto_review_on_chosen_on_the_hub_reaches_the_settings(self):
        """Harm: the hub unable to turn automatic review on."""
        s = scenario.Scenario(self)
        userconfig.refresh({constants.OPTION_PREFIX + 'AUTO_REVIEW': 'on'})
        self.assertEqual(settings_lib.auto_review(
            settings_lib.load(s.project)), 'on')

    def test_a_settings_file_model_beats_the_default_within_the_limit(self):
        """Harm: a person's settings file ignored, or allowed past the
        limit they set on the hub."""
        s = scenario.Scenario(self, steps={'discovery': {'model': 'haiku'}},
                              deadline_s=30)
        s.fake.plan([clean('intent'), clean('ears')])
        s.review()
        argv = s.fake.calls()[-1]['argv']
        self.assertEqual(argv[argv.index('--model') + 1], 'haiku')
        self.assertEqual(settings_lib.load(s.project)['deadline_s'], 30)
        capped = scenario.Scenario(self, steps={'fixer': {'model': 'opus'}})
        userconfig.refresh({constants.OPTION_PREFIX + 'MAX_MODEL': 'sonnet'})
        capped.fake.plan([clean('intent'), clean('ears')])
        out, _ = capped.review()
        self.assertIn('fixer model opus lowered to sonnet (max_model)',
                      out['warnings'])

    def test_the_readme_lists_every_settings_key(self):
        """Harm: a setting only reachable by reading the code."""
        with open(os.path.join(support.REPO_ROOT, 'README.md'),
                  encoding='utf-8') as handle:
            readme = handle.read()
        missing = [key for key in settings_lib.defaults()
                   if f'`{key}' not in readme]
        self.assertEqual(missing, [])

    def test_the_hub_module_says_hello_and_sends_notices(self):
        """Harm: fresheyes broken without the hub, or the person never told
        on the default path."""
        with open(os.path.join(support.REPO_ROOT, 'hooks', 'hub.tsx'),
                  encoding='utf-8') as handle:
            text = handle.read()
        with open(os.path.join(support.REPO_ROOT, 'hooks', 'hooks.json'),
                  encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['modules'], ['./hub.tsx'])
        start = text.index("on('session.start'")
        end = text.index("on('turn.complete'")
        self.assertIn('hubHello($', text[start:end])
        self.assertIn("level: notice.level === 'info' ? 'info' : 'warning'",
                      text)
        self.assertIn('notices.jsonl', text)
        self.assertIn('Copyright (c) 2026 Plagemes', text)
        self.assertIn('// #region @vendored shared/hub-client.ts', text)
        for fallback in ('$.ui.toast(text)', 'catch {'):
            self.assertIn(fallback, text)

    def test_one_notice_for_a_wait_or_a_warned_pass_on_either_path(self):
        """Harm: a person never told on the default path, or told twice."""
        s = scenario.Scenario(self)
        s.fake.plan(round_one_two_findings())
        s.review()
        mark_all(s, 'contest', 'fine')
        s.review()
        s.review()
        controller.status(s.project, TARGET, cwd=s.project)
        mine = [n for n in notices.read() if n['project'] == s.project]
        self.assertEqual(len(mine), 1)
        self.assertIn('waits for you', mine[0]['title'])
        hooked = scenario.Scenario(self, work='# R\n\n1. It shall save.\n',
                                   auto_review='on')
        queue.add(hooked.project, TARGET, 'write')
        hooked.fake.plan([clean('ears')])
        hook_review.handle({'cwd': hooked.project, 'session_id': 's'},
                           _env())
        hooked.review()
        mine = [n for n in notices.read() if n['project'] == hooked.project]
        self.assertEqual(len(mine), 1)
        self.assertIn('intent not judged', mine[0]['body'])


class KnowledgeTest(unittest.TestCase):
    """The knowledge ships whole, scrubbed, and within its licences."""

    _ROOT = os.path.join(support.REPO_ROOT, 'knowledge')
    _PERSONAL = re.compile(r'/Users/|/home/[a-z]|~/personal|C:\\Users|'
                           r'Dhana|madharapakam|@interviewkickstart|'
                           r'[A-Za-z0-9._%+-]+@gmail\.com')

    def _files(self):
        for root, _, names in os.walk(self._ROOT):
            for name in names:
                if name.endswith('.md'):
                    yield os.path.join(root, name)

    def test_no_personal_path_or_name_ships(self):
        """Harm: personal details published with the plugin."""
        for path in self._files():
            text = state.read_text(path)
            self.assertIsNone(self._PERSONAL.search(text), path)

    def test_no_protected_excerpt_ships(self):
        """Harm: a protected text copied into a public repository."""
        licences = state.read_text(os.path.join(self._ROOT, 'references',
                                                'LICENSES.md'))
        rows = re.findall(r'^\| \[([^\]]+)\]\(([^)]+)\) \|.*\| ([^|]+) \|$',
                          licences, re.M)
        decided = {}
        for name, link, decision in rows:
            path = os.path.normpath(os.path.join(self._ROOT, 'references',
                                                 link))
            decided[path] = decision.strip()
        for folder in (('references', 'reviewing-work'),
                       ('research', 'sources')):
            root = os.path.join(self._ROOT, *folder)
            for name in os.listdir(root):
                if name == 'index.md':
                    continue
                path = os.path.join(root, name)
                self.assertIn(path, decided, f'no licence row for {name}')
                if decided[path] != 'stub':
                    continue
                text = state.read_text(path)
                self.assertIn('**Not copied.**', text, name)
                quoted = ' '.join(line[1:] for line in text.splitlines()
                                  if line.startswith('>'))
                self.assertLessEqual(len(quoted), 400, name)

    def test_every_page_a_card_names_is_shipped(self):
        """Harm: a card naming knowledge the reviewer cannot read."""
        from fresheyes import cards  # pylint: disable=import-outside-toplevel
        settings = settings_lib.defaults()
        pages = set()
        for perspective in kinds.perspectives(settings).values():
            pages.update(perspective['knowledge'])
        for step_name in constants.STEPS:
            if step_name != 'discovery':
                pages.update(cards.step_prompt(step_name)[1])
        self.assertTrue(pages)
        for page in pages:
            self.assertTrue(os.path.isfile(os.path.join(
                self._ROOT, 'reviewing-work', f'{page}.md')), page)


if __name__ == '__main__':
    unittest.main()
