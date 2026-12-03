"""A project with a requirements file and a fake claude, for review tests."""

import json
import os

import support
from fresheyes import controller
from fresheyes import state
from fresheyes import store as store_lib

WORK = '''# Requirements

## Request

Save a file and tell the person it saved.

## Requirements

1. The system shall store the file and show Saved.
   Check: open the file after saving.
2. The system shall respond quickly.
'''
TARGET = 'docs/requirements.md'
# The person's ask, typed in the chat (the request since v0.4).
ASK = 'Save a file and tell the person it saved.'
STORE = 'shall store the file and show Saved'
QUICK = 'respond quickly'
FIXED = WORK.replace('1. The system shall store the file and show Saved.',
                     '1. The system shall store the file.\n'
                     '   Check: open the file.\n'
                     '3. The system shall show Saved after storing.')
FIXER = '"goal": "Fix only'
FIX_CHECK = '"goal": "For each listed finding'
BREAK = '"goal": "Find Blocker'
CAUSE = '"goal": "Name the assumption'
# The v0.1 tests' small requirements file ran intent and ears once; at v0.2's
# default level (medium) the requirements kind adds whole-list, so these
# tests keep v0.1's pair (BUILD-LOG, v0.2 decisions).
V01_LEVELS = {'light': {'perspectives': ['intent', 'ears'], 'runs': 1},
              'medium': {'perspectives': ['intent', 'ears'], 'runs': 1},
              'strong': {'perspectives': ['intent', 'ears'], 'runs': 2}}


def finding(severity, quote=None, line=1, absence=None, evidence='why',
            file=TARGET, asked_quote=None):
    """Returns one finding as a reviewer answers it."""
    return {'severity': severity, 'location': {'file': file, 'line': line},
            'quote': quote, 'absence': absence, 'evidence': evidence,
            'asked_quote': asked_quote}


def discovery(items):
    """Returns a discovery answer: items is {item id: [findings]}."""
    return {'items': [{'item': item, 'verdict': 'fail' if found else 'pass',
                       'findings': found} for item, found in items.items()]}


def step(perspective, answer, **extra):
    """Returns a fake plan step answering for one perspective's reviewer."""
    return dict({'when': [f'against the {perspective} checklist'],
                 'answer': answer}, **extra)


def clean(perspective):
    """Returns a plan step with no findings for a perspective."""
    return step(perspective, {'items': []})


class Scenario:
    """A project, its target and a fake claude, for one test."""

    def __init__(self, test, work=WORK, chat=(ASK,), **settings):
        self.test = test
        self.fake = support.FakeModel()
        values = dict({'retries': 0, 'deadline_s': 20,
                       'kinds': {'requirements': {'levels': V01_LEVELS}}},
                      **settings)
        self.home = self.fake.use(test, **values)
        support.pass_isolation()
        self.project = support.new_project(test)
        self.write(work)
        self.store = store_lib.Store(self.project, TARGET)
        self.transcript = (support.chat(support.new_project(test), chat)
                           if chat else None)

    def write(self, text, name=TARGET):
        """Writes a file of the project."""
        state.write_text(os.path.join(self.project, *name.split('/')), text)

    def read(self, name=TARGET):
        """Returns a file of the project."""
        return state.read_text(os.path.join(self.project, *name.split('/')))

    def review(self, request=None, **kwargs):
        """Runs review in the person's chat (self.transcript); returns
        (output, code)."""
        kwargs.setdefault('transcript', self.transcript)
        return controller.review(self.project, TARGET, request,
                                 cwd=self.project, **kwargs)

    def stop_event(self):
        """Returns the Stop hook's input for this chat."""
        return {'cwd': self.project, 'session_id': 'sess',
                'transcript_path': self.transcript}

    def cards(self, word=''):
        """Returns the cards of every call whose card holds word."""
        found = []
        for call in self.fake.calls():
            try:
                card = json.loads(call['prompt'])
            except ValueError:
                continue
            if word in call['prompt']:
                found.append(card)
        return found

    def findings(self, cycle=None):
        """Returns the cycle's list."""
        return self.store.read_list(cycle or self.store.cycles()[-1])

    def cycle(self):
        """Returns the latest cycle."""
        return self.store.latest()

    def report(self):
        """Returns the latest report's text."""
        return state.read_text(self.store.report_path(
            self.store.cycles()[-1]))


def fixer(text, results=(), **extra):
    """Returns a plan step for the fixer: it writes its copy and answers."""
    return dict({'when': [FIXER], 'write': {TARGET: text},
                 'answer': {'results': [{'finding': ident, 'done': 'edited',
                                         'what': 'fixed it'}
                                        for ident in results]}}, **extra)


def fix_check(verdicts, **extra):
    """Returns a plan step for a fix checker: verdicts is {id: result}."""
    return dict({'when': [FIX_CHECK], 'repeat': True, 'answer': {'results': [
        {'finding': ident, 'result': result, 'evidence': 'line 9'}
        for ident, result in verdicts.items()]}}, **extra)


def break_check(findings=(), **extra):
    """Returns a plan step for the break checker."""
    return dict({'when': [BREAK], 'answer': {'findings': list(findings)}},
                **extra)


def round_one_two_findings():
    """Returns plan steps for a round 1 with two Major findings."""
    return [clean('intent'), step('ears', discovery({
        'ears.one-thing': [finding('Major', STORE, 9)],
        'ears.testable': [finding('Major', QUICK, 11)]}))]


def mark_all(s, mark='fix', evidence=None):
    """Marks every open finding."""
    for one in s.findings():
        if one['status'] == 'open':
            controller.decide(s.project, TARGET, one['id'], mark, evidence,
                              cwd=s.project)


def cause(assumption='the check line is read as part of the requirement',
          **extra):
    """Returns a plan step for a cause finder."""
    return dict({'when': [CAUSE], 'repeat': True, 'answer': {
        'finding': '', 'assumption': assumption, 'evidence': 'line 10'}},
        **extra)
