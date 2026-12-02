"""One target's files under .fresheyes/targets/<target>/ (spec.md, Files).

Per target: reviews.jsonl (one record per round), lock, queued; per cycle:
cycle-<n>/cycle.json (the cycle's state, settings and pass bar), list.json,
round-<r>/<the work's path> (the copy), request.md, decisions.jsonl,
rulings.jsonl, proposals.jsonl, report.md.
"""

import os
import re

from fresheyes import state

_CYCLE = re.compile(r'^cycle-(\d+)$')
RECORDS = 'reviews.jsonl'
QUEUED = 'queued'
DECISIONS = 'decisions.jsonl'
RULINGS = 'rulings.jsonl'
PROPOSALS = 'proposals.jsonl'


class Store:
    """The files of one target."""

    def __init__(self, project_root, target):
        self.project_root = project_root
        self.target = state.target_path(target)
        self.dir = state.target_dir(project_root, self.target)

    def work_path(self):
        """Returns the target's absolute path in the project."""
        return os.path.join(self.project_root, *self.target.split('/'))

    def read_work(self):
        """Returns the target's text, or None when it cannot be read."""
        return state.read_text(self.work_path())

    def cycle_dir(self, number):
        """Returns cycle-<n>/."""
        return os.path.join(self.dir, f'cycle-{number}')

    def cycles(self):
        """Returns the cycle numbers there are, oldest first."""
        if not os.path.isdir(self.dir):
            return []
        numbers = []
        for name in os.listdir(self.dir):
            found = _CYCLE.match(name)
            if found:
                numbers.append(int(found.group(1)))
        return sorted(numbers)

    def read_cycle(self, number):
        """Returns cycle-<n>/cycle.json, or None."""
        data = state.read_json(os.path.join(self.cycle_dir(number),
                                            'cycle.json'), {})
        return data or None

    def latest(self):
        """Returns the newest cycle, or None."""
        numbers = self.cycles()
        return self.read_cycle(numbers[-1]) if numbers else None

    def write_cycle(self, cycle):
        """Writes a cycle's cycle.json."""
        state.ensure_state_root(self.project_root)
        state.write_json(os.path.join(self.cycle_dir(cycle['cycle']),
                                      'cycle.json'), cycle)

    def copy_path(self, number, round_number):
        """Returns cycle-<n>/round-<r>/<the work's path>."""
        return os.path.join(self.cycle_dir(number), f'round-{round_number}',
                            *self.target.split('/'))

    def save_copy(self, number, round_number, text):
        """Keeps the round's copy of the work."""
        state.write_text(self.copy_path(number, round_number), text)

    def read_copy(self, number, round_number):
        """Returns a round's copy, or None."""
        return state.read_text(self.copy_path(number, round_number))

    def read_list(self, number):
        """Returns cycle-<n>/list.json ([] when there is none)."""
        return state.read_json(os.path.join(self.cycle_dir(number),
                                            'list.json'), [])

    def write_list(self, number, findings):
        """Writes cycle-<n>/list.json."""
        state.write_json(os.path.join(self.cycle_dir(number), 'list.json'),
                         findings)

    def append_record(self, record):
        """Appends one round record to reviews.jsonl."""
        state.ensure_state_root(self.project_root)
        state.append_jsonl(os.path.join(self.dir, RECORDS), record)

    def records(self):
        """Returns every round record, oldest first."""
        return state.read_jsonl(os.path.join(self.dir, RECORDS))

    def append(self, number, name, entry):
        """Appends one line to a cycle's JSON lines file."""
        state.append_jsonl(os.path.join(self.cycle_dir(number), name), entry)

    def read(self, number, name):
        """Returns a cycle's JSON lines file."""
        return state.read_jsonl(os.path.join(self.cycle_dir(number), name))

    def write_file(self, number, name, text):
        """Writes a whole text file in a cycle's folder."""
        state.write_text(os.path.join(self.cycle_dir(number), name), text)

    def read_file(self, number, name):
        """Returns a text file of a cycle's folder, or None."""
        return state.read_text(os.path.join(self.cycle_dir(number), name))

    def report_path(self, number):
        """Returns cycle-<n>/report.md."""
        return os.path.join(self.cycle_dir(number), 'report.md')
