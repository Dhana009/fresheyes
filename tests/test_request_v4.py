"""v0.4: the request comes from the person's own messages in the chat.

The v0.4 plan (docs/design/v0.4/plan.md): the chat reader and its window,
the session record, the order of sources, the card and report, the
asked_quote rule and the Stop hook path. Each test names the harm it
prevents.
"""

import json
import os
import subprocess
import unittest

import scenario
from scenario import clean, discovery, finding, step, ASK, TARGET
import support
from fresheyes import constants
from fresheyes import controller
from fresheyes import hook_prompt
from fresheyes import hook_review
from fresheyes import kinds
from fresheyes import queue
from fresheyes import sessions
from fresheyes import settings as settings_lib
from fresheyes import transcript

_SETTINGS = {'request_before': 2, 'request_messages': 5,
             'request_messages_no_anchor': 3, 'request_chars': 4000,
             'request_short_words': 3}


def _meta(text, **flags):
    """Returns a user entry that is not the person speaking."""
    return dict({'type': 'user', 'message': {'role': 'user',
                                             'content': text}}, **flags)


def _queued(text, **fields):
    """Returns a message sent while the agent worked (an attachment)."""
    return {'type': 'attachment', 'attachment': dict(
        {'type': 'queued_command', 'commandMode': 'prompt',
         'origin': {'kind': 'human'}, 'prompt': text}, **fields)}


def _call(name, tool_input):
    """Returns an assistant entry with one tool call."""
    return {'type': 'assistant', 'message': {'role': 'assistant', 'content': [
        {'type': 'tool_use', 'id': 'x', 'name': name, 'input': tool_input}]}}


def _window(test, messages, settings=None, paths=(TARGET,)):
    """Returns transcript.window() over a chat of these messages."""
    path = support.chat(support.new_project(test), messages)
    return transcript.window(path, list(paths), dict(_SETTINGS,
                                                     **(settings or {})))


class ReaderTest(unittest.TestCase):
    """Which messages count as the person's."""

    def test_only_what_the_person_typed_counts(self):
        """Harm: a tool result, Claude Code's own text or a plugin's prompt
        judged as the person's request."""
        messages = [
            'Keep every backup for a week, please.',
            {'type': 'user', 'message': {'role': 'user', 'content': [
                {'type': 'tool_result', 'tool_use_id': 'x',
                 'content': 'tool output words here'}]}},
            _meta('Claude Code added this note itself', isMeta=True),
            _meta('A summary of the earlier chat goes here',
                  isCompactSummary=True),
            _meta('A subagent talking to its parent here', isSidechain=True),
            dict(_meta('The say-it-once plugin sent a message'),
                 origin={'kind': 'plugin', 'name': 'say-it-once'},
                 promptSource='system'),
            '<local-command-stdout>output</local-command-stdout>',
            '<system-reminder>Remember the plan files here</system-reminder>',
            '<command-name>/clear</command-name> <command-message>clear'
            '</command-message>',
            '[Request interrupted by user for tool use]',
            '<task-notification>a background task has finished'
            '</task-notification>',
            _meta('<system-reminder>An entry with no origin</system-reminder>'),
            _meta('This session is being continued from an earlier chat.'),
            dict(_meta('Another Claude session sent a message here.'),
                 origin={'kind': 'peer'}, promptSource='system'),
            dict(_meta('A background task has finished its work.'),
                 origin={'kind': 'task-notification'}),
            'fresheyes rule docs/x.md c1-r1-ears-1 overrule',
            'ok', 'yes go on',
            'And send me a note when one fails.',
            _queued('Typed while the agent worked: use the old format.'),
            _queued('<task-notification>a task ended</task-notification>',
                    origin={'kind': 'task-notification'},
                    commandMode='task-notification'),
        ]
        chosen, seen = _window(self, messages,
                               {'request_messages_no_anchor': 12})
        self.assertEqual(chosen, [
            'Keep every backup for a week, please.',
            'And send me a note when one fails.',
            'Typed while the agent worked: use the old format.'])
        self.assertEqual(seen, {'anchored': False, 'messages': 3, 'of': 3})

    def test_a_missing_or_broken_transcript_reads_as_none(self):
        """Harm: a review that crashes on a bad chat file."""
        folder = support.new_project(self)
        broken = os.path.join(folder, 'broken.jsonl')
        with open(broken, 'w', encoding='utf-8') as out:
            out.write('{not json\n[1, 2]\n')
        for path in (None, os.path.join(folder, 'gone.jsonl'), broken):
            self.assertEqual(transcript.window(path, [TARGET], _SETTINGS)[0],
                             [])


class WindowTest(unittest.TestCase):
    """Which of the person's messages a review of this work uses."""

    def test_the_window_starts_a_few_messages_before_the_work_is_touched(
            self):
        """Harm: an earlier topic in a long chat judged as this work's
        request."""
        messages = ['First let us fix the website header.',
                    'Now push the repos please, all of them.',
                    'Write the requirements for nightly backups.',
                    'Who uses it: the ops team and the auditors.',
                    _call('Write', {'file_path': '/p/' + TARGET,
                                    'content': 'draft'}),
                    'Also keep seven copies, not five.']
        chosen, seen = _window(self, messages)
        self.assertEqual(chosen, [
            'Write the requirements for nightly backups.',
            'Who uses it: the ops team and the auditors.',
            'Also keep seven copies, not five.'])
        self.assertTrue(seen['anchored'])

    def test_an_edit_a_bash_or_a_script_call_naming_the_work_anchors_it(
            self):
        """Harm: work written by a command or script never anchored, so
        unrelated talk is judged."""
        before = ['An old topic about the website colours.',
                  'Another old topic about pushing repos.',
                  'The ask for this work, in my words.']
        for call in (_call('Edit', {'file_path': '/p/' + TARGET,
                                    'old_string': 'a', 'new_string': 'b'}),
                     _call('Bash', {'command': f'cat > {TARGET} <<EOF'}),
                     _call('REPL', {'code': f'await write("{TARGET}", s)'})):
            chosen, _ = _window(self, before + [call], {'request_before': 1})
            self.assertEqual(chosen, ['The ask for this work, in my words.'])

    def test_a_long_window_keeps_the_first_ask_and_the_newest(self):
        """Harm: the first ask, or the latest steering, cut from a long
        talk."""
        messages = [f'Message number {n} about this work.'
                    for n in range(1, 4)]
        messages.append(_call('Write', {'file_path': TARGET}))
        messages += [f'Later message {n} about this work.'
                     for n in range(1, 8)]
        chosen, seen = _window(self, messages)
        self.assertEqual(chosen, ['Message number 2 about this work.',
                                  'Message number 3 about this work.',
                                  'Later message 5 about this work.',
                                  'Later message 6 about this work.',
                                  'Later message 7 about this work.'])
        self.assertEqual((seen['messages'], seen['of']), (5, 9))

    def test_with_no_anchor_it_takes_the_newest(self):
        """Harm: a file never touched in this chat reviewed against
        nothing, or against the whole chat."""
        messages = [f'Message number {n} in this chat.' for n in range(1, 6)]
        chosen, seen = _window(self, messages)
        self.assertEqual(chosen, [f'Message number {n} in this chat.'
                                  for n in (3, 4, 5)])
        self.assertFalse(seen['anchored'])

    def test_each_message_is_cut_at_request_chars(self):
        """Harm: one pasted log filling the reviewer's card."""
        chosen, _ = _window(self, ['word ' * 50], {'request_chars': 20})
        self.assertEqual(chosen, ['word word word word  [cut]'])

    def test_the_four_settings_have_their_defaults(self):
        """Harm: a window that silently changes size between versions."""
        defaults = settings_lib.defaults()
        self.assertEqual({key: defaults[key] for key in _SETTINGS},
                         {'request_before': 12, 'request_messages': 30,
                          'request_messages_no_anchor': 12,
                          'request_chars': 4000, 'request_short_words': 3})


class SessionRecordTest(unittest.TestCase):
    """The UserPromptSubmit hook records where each session's chat is."""

    def test_each_session_reads_only_its_own_record(self):
        """Harm: another chat's messages judged as this person's request."""
        project = support.new_project(self)
        for session, path in (('s1', '/chats/one.jsonl'),
                              ('s2', '/chats/two.jsonl')):
            hook_prompt.main(json.dumps({
                'cwd': project, 'session_id': session,
                'transcript_path': path, 'prompt': 'hello there friend'}),
                support.clean_environ())
        self.assertEqual(sessions.transcript('s1'), '/chats/one.jsonl')
        self.assertEqual(sessions.transcript('s2'), '/chats/two.jsonl')
        self.assertIsNone(sessions.transcript('s3'))
        self.assertIsNone(sessions.transcript(None))


class SourceTest(unittest.TestCase):
    """The order of the request's sources, and what the card shows."""

    def test_the_persons_words_win_over_ask_and_the_request_section(self):
        """Harm: the author's retelling judged as the request."""
        s = scenario.Scenario(self, chat=('Back up nightly and keep seven.',))
        s.fake.plan([clean('intent'), clean('ears')])
        out, _ = s.review(options={'ask': 'save files'})
        for card in s.cards('"goal"'):
            self.assertEqual(card['their_words']['source'],
                             'your messages in this chat')
            self.assertEqual(card['their_words']['text'],
                             'Back up nightly and keep seven.')
            self.assertNotIn('save files', json.dumps(card))
        self.assertTrue(out['line'].startswith(
            'fresheyes: request: your messages in this chat'))
        report = s.report()
        self.assertIn('(1 of 1 messages, the newest; the work was not '
                      'touched in this chat)', report)
        self.assertIn("The author's summary (--ask; shown, never judged "
                      'against):\n\n> save files', report)

    def test_no_chat_and_no_file_never_judges_against_ask(self):
        """Harm: the author's --ask or Request section used as the request
        when the person's words are missing."""
        s = scenario.Scenario(self, chat=None)
        s.fake.plan([clean('ears')])
        out, code = s.review(options={'ask': 'save files'})
        self.assertEqual(s.cards('the intent checklist'), [])
        self.assertEqual(s.cycle()['their_words'], {'source': 'none'})
        self.assertEqual((out['state'], code), ('passed', 0))
        self.assertIn('intent not judged: no request from the person',
                      out['warnings'][0])

    def test_a_request_file_is_used_when_there_is_no_chat(self):
        """Harm: a script run with a request file judged against nothing."""
        s = scenario.Scenario(self, chat=None)
        s.write('Keep seven copies.\n', 'request.md')
        s.fake.plan([clean('intent'), clean('ears')])
        s.review(request='request.md')
        self.assertEqual(s.cycle()['their_words'],
                         {'source': 'request.md',
                          'text': 'Keep seven copies.\n'})

    def test_the_request_is_read_once_per_cycle(self):
        """Harm: later rounds judged against words said after round 1."""
        s = scenario.Scenario(self)
        s.fake.plan(scenario.round_one_two_findings())
        s.review()
        with open(s.transcript, 'a', encoding='utf-8') as out:
            out.write(json.dumps({'type': 'user',
                                  'origin': {'kind': 'human'},
                                  'message': {'role': 'user', 'content':
                                              'A new thing said later on.'}})
                      + '\n')
        scenario.mark_all(s)
        s.fake.plan([scenario.fixer(scenario.FIXED),
                     scenario.fix_check({'c1-r1-ears-1': 'fixed',
                                         'c1-r1-ears-2': 'fixed'}),
                     scenario.break_check()])
        s.review()
        for card in s.cards('"goal"'):
            self.assertEqual(card['their_words']['text'], ASK)
        self.assertEqual(s.store.read_file(1, 'request.md'), ASK)


class AskedQuoteTest(unittest.TestCase):
    """Every finding about the request quotes the person's own words."""

    def test_the_request_perspectives_carry_the_flag_and_schema_the_field(
            self):
        """Harm: the quote rule silently off for a request perspective."""
        every = kinds.perspectives(settings_lib.load(
            support.new_project(self)))
        self.assertEqual(every['intent']['quotes_request'],
                         ['intent.need', 'intent.scope', 'intent.non-goals'])
        self.assertEqual(every['asked']['quotes_request'],
                         ['asked.need', 'asked.scope', 'asked.ruled-out'])
        self.assertEqual(every['quick']['quotes_request'], ['quick.asked'])
        self.assertEqual(every['ears']['quotes_request'], [])
        for name in ('discovery.json', 'break-checker.json'):
            with open(os.path.join(support.REPO_ROOT, 'fresheyes',
                                   'schemas', name), encoding='utf-8') as one:
                self.assertIn('"asked_quote"', one.read())

    def _intent(self, asked_quote):
        """Returns (output, scenario) for one intent finding."""
        s = scenario.Scenario(self)
        s.fake.plan([step('intent', discovery({'intent.need': [finding(
            'Major', 'shall store the file and show Saved', 9,
            asked_quote=asked_quote)]})), clean('ears')])
        out, _ = s.review()
        return out, s

    def test_an_intent_finding_without_the_persons_words_is_dropped(self):
        """Harm: a need the person never asked for reported as missing."""
        for quote in (None, 'Encrypt every file with a new key.'):
            out, s = self._intent(quote)
            self.assertEqual((out['state'], out['open']), ('passed', []))
            self.assertIn('asked_quote', s.report().split(
                '## Dropped by code')[1])

    def test_an_intent_finding_quoting_the_person_is_kept_and_shown(self):
        """Harm: a real request finding lost, or shown without the line it
        rests on."""
        quote = ('\N{LEFT DOUBLE QUOTATION MARK}tell the person '
                 '\N{HORIZONTAL ELLIPSIS} saved'
                 '\N{RIGHT DOUBLE QUOTATION MARK}')
        out, s = self._intent(quote)
        self.assertEqual(out['open'], ['c1-r1-intent-1'])
        self.assertIn(f'(your words: "{quote}")', s.report())

    def test_an_asked_finding_follows_the_same_rule(self):
        """Harm: the rule enforced for intent and skipped for asked."""
        s = scenario.Scenario(self, work='# unused\n',
                              chat=('Keep seven copies of every file.',))
        s.write('Keep two copies.\n', 'notes.md')
        for name, quote, kept in (('right', 'Keep seven copies', 1),
                                  ('wrong', 'Keep nine copies', 0)):
            s.fake.plan([dict(step('asked', discovery({'asked.need': [
                finding('Major', 'Keep two copies.', 1, file='notes.md',
                        asked_quote=quote)]})), repeat=True),
                         dict(clean('correct'), repeat=True)])
            out, _ = controller.review(
                s.project, None, None, cwd=s.project,
                transcript=s.transcript,
                options={'work': ['notes.md'], 'level': 'medium',
                         'name': name})
            self.assertEqual(len(out['open']), kept, name)


class StopHookTest(unittest.TestCase):
    """The automatic review judges against the chat words too."""

    def test_the_stop_hook_passes_the_chat_to_the_review(self):
        """Harm: automatic reviews judged against the author's text."""
        s = scenario.Scenario(self, chat=('Back up nightly and keep seven.',),
                              auto_review='on')
        queue.add(s.project, TARGET, 'write')
        s.fake.plan([clean('intent'), clean('ears')])
        hook_review.handle(s.stop_event(), support.clean_environ())
        self.assertEqual(s.cycle()['their_words']['text'],
                         'Back up nightly and keep seven.')


class FrontDoorTest(unittest.TestCase):
    """bin/fresheyes review finds the chat by the session id."""

    def test_the_command_reads_its_own_sessions_chat(self):
        """Harm: the agent's own review never seeing the person's words."""
        s = scenario.Scenario(self, chat=('Back up nightly and keep seven.',))
        sessions.record('sess-cli', s.transcript)
        s.fake.plan([clean('intent'), clean('ears')])
        env = dict(support.clean_environ(),
                   **{constants.SESSION_ENV: 'sess-cli'})
        done = subprocess.run([support.BIN, 'review', TARGET], cwd=s.project,
                              env=env, capture_output=True, text=True,
                              check=False)
        out = json.loads(done.stdout.strip().splitlines()[-1])
        self.assertTrue(out['line'].startswith(
            'fresheyes: request: your messages in this chat'), out)


if __name__ == '__main__':
    unittest.main()
