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


def finding(severity, quote=None, line=1, absence=None, evidence='why'):
    """Returns one finding as a reviewer answers it."""
    return {'severity': severity, 'location': {'file': TARGET, 'line': line},
            'quote': quote, 'absence': absence, 'evidence': evidence}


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

    def __init__(self, test, work=WORK, **settings):
        self.test = test
        self.fake = support.FakeModel()
        values = dict({'retries': 0, 'deadline_s': 20}, **settings)
        self.home = self.fake.use(test, **values)
        support.pass_isolation()
        self.project = support.new_project(test)
        self.write(work)
        self.store = store_lib.Store(self.project, TARGET)

    def write(self, text, name=TARGET):
        """Writes a file of the project."""
        state.write_text(os.path.join(self.project, *name.split('/')), text)

    def read(self, name=TARGET):
        """Returns a file of the project."""
        return state.read_text(os.path.join(self.project, *name.split('/')))

    def review(self, request=None, **kwargs):
        """Runs review; returns (output, code)."""
        return controller.review(self.project, TARGET, request,
                                 cwd=self.project, **kwargs)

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
