"""One review's files under .fresheyes/targets/<id>/ (spec.md, Files).

A review is named by its id (v0.2 spec part 1): a file's project-relative
path for the v0.1 form, else the --work review's name or hash. Per review:
work.json (the --work paths; none for the v0.1 form, whose one path is the
id), reviews.jsonl (one record per round), lock, queued; per cycle:
cycle-<n>/cycle.json (the cycle's state, settings and pass bar), list.json,
round-<r>/<each work path> (the copies), request.md, decisions.jsonl,
rulings.jsonl, proposals.jsonl, report.md. .fresheyes/index.json maps each
work path to the ids of its open cycles.
"""

import os
import re

from fresheyes import files
from fresheyes import state

_CYCLE = re.compile(r'^cycle-(\d+)$')
RECORDS = 'reviews.jsonl'
QUEUED = 'queued'
ASKED = 'asked'
DECISIONS = 'decisions.jsonl'
RULINGS = 'rulings.jsonl'
PROPOSALS = 'proposals.jsonl'
WORK = 'work.json'
INDEX = 'index.json'
INDEX_LOCK = 'index.lock'
FIXER_COPY = 'fixer-copy'
CAUSES = 'causes.json'
ATTEMPTS = 'attempts'
PENDING_FIX = 'pending-fix'
ENDED = ('passed', 'closed_unresolved', 'rewritten')


def index_path(project_root):
    """Returns .fresheyes/index.json."""
    return os.path.join(state.state_root(project_root), INDEX)


def open_ids(project_root, path):
    """Returns the ids of the open cycles whose work holds a path."""
    return list(state.read_json(index_path(project_root), {}).get(path, []))


def _update_index(project_root, ident, paths, is_open):
    """Adds or removes one id under each of its paths in index.json, under
    a short project-wide lock, so two reviews at once lose no entry."""
    with state.held(os.path.join(state.state_root(project_root),
                                 INDEX_LOCK)):
        _change_index(project_root, ident, paths, is_open)


def _change_index(project_root, ident, paths, is_open):
    """The read, change and write of index.json (under its lock)."""
    index = state.read_json(index_path(project_root), {})
    changed = False
    for path in paths:
        ids = index.get(path, [])
        if is_open and ident not in ids:
            index[path] = ids + [ident]
            changed = True
        elif not is_open and ident in ids:
            ids = [one for one in ids if one != ident]
            if ids:
                index[path] = ids
            else:
                index.pop(path, None)
            changed = True
    if changed:
        state.write_json(index_path(project_root), index)


def new_spent():
    """Returns nothing spent: processes, their cost, replies with none."""
    return {'processes': 0, 'cost_usd': 0.0, 'cost_missing': 0,
            'by_step': {}}


class Store:
    """The files of one review."""

    def __init__(self, project_root, target):
        self.project_root = project_root
        self.target = state.target_path(target)
        self.dir = state.target_dir(project_root, self.target)
        self.spent = new_spent()

    def spend(self, outcomes, jobs=None):
        """Adds what processes spent, until the next round record, also by
        step when the jobs are given."""
        for index, outcome in enumerate(outcomes):
            self.spent['processes'] += outcome.tries
            self.spent['cost_usd'] += outcome.cost
            self.spent['cost_missing'] += outcome.cost_missing
            if jobs is not None and index < len(jobs):
                steps = self.spent['by_step']
                step = jobs[index].step
                steps[step] = steps.get(step, 0.0) + outcome.cost

    def take_spent(self):
        """Returns what processes spent since the last round record, and
        starts again from nothing."""
        spent, self.spent = self.spent, new_spent()
        return spent

    def paths(self):
        """Returns the work's project-relative paths: work.json's, else the
        id itself (the v0.1 form)."""
        data = state.read_json(os.path.join(self.dir, WORK), {})
        paths = data.get('paths')
        return list(paths) if paths else [self.target]

    def is_work_id(self):
        """Returns whether this review was started with --work."""
        return os.path.isfile(os.path.join(self.dir, WORK))

    def write_paths(self, paths):
        """Keeps a --work review's paths in work.json."""
        state.ensure_state_root(self.project_root)
        state.write_json(os.path.join(self.dir, WORK), {'paths': list(paths)})

    def work_path(self, path=None):
        """Returns a work file's absolute path in the project."""
        return os.path.join(self.project_root,
                            *(path or self.paths()[0]).split('/'))

    def read_work(self):
        """Returns the work's files (files.Work), or None when one cannot be
        read."""
        return files.read(self.project_root, self.paths())

    def write_work(self, work, only=None):
        """Writes work files into the project."""
        files.write(self.project_root, work, only)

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
        """Writes a cycle's cycle.json and keeps index.json in step."""
        state.ensure_state_root(self.project_root)
        state.write_json(os.path.join(self.cycle_dir(cycle['cycle']),
                                      'cycle.json'), cycle)
        _update_index(self.project_root, self.target, self.paths(),
                      cycle['state'] not in ENDED)

    def copy_dir(self, number, round_number):
        """Returns cycle-<n>/round-<r>/, which holds the work's copies under
        their project-relative paths."""
        return os.path.join(self.cycle_dir(number), f'round-{round_number}')

    def save_copy(self, number, round_number, work):
        """Keeps the round's copy of the work."""
        files.write(self.copy_dir(number, round_number), work)

    def read_copy(self, number, round_number):
        """Returns a round's copy (files.Work), or None."""
        return files.read(self.copy_dir(number, round_number), self.paths())

    def save_fixer_copy(self, number, work):
        """Keeps the fixer's copy beside the cycle, for its write-back."""
        files.write(os.path.join(self.cycle_dir(number), FIXER_COPY), work)

    def read_fixer_copy(self, number):
        """Returns the fixer's kept copy (files.Work), or None."""
        return files.read(os.path.join(self.cycle_dir(number), FIXER_COPY),
                          self.paths())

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

    def read_causes(self, number):
        """Returns cycle-<n>/causes.json (the v0.5 pilot), or None."""
        return state.read_json(os.path.join(self.cycle_dir(number),
                                            CAUSES), {}) or None

    def write_causes(self, number, record):
        """Writes cycle-<n>/causes.json, beside the frozen list."""
        state.write_json(os.path.join(self.cycle_dir(number), CAUSES),
                         record)

    def save_attempt(self, number, cause_id, attempt, work, diff):
        """Keeps a cause's fix that was not kept, and its diff, for the
        cause finder."""
        folder = os.path.join(self.cycle_dir(number), ATTEMPTS,
                              f'{cause_id}-{attempt}')
        files.write(folder, work)
        state.write_text(folder + '.diff', diff)

    def read_attempt(self, number, cause_id, attempt):
        """Returns (the attempt's copy or None, its diff or None)."""
        folder = os.path.join(self.cycle_dir(number), ATTEMPTS,
                              f'{cause_id}-{attempt}')
        return (files.read(folder, self.paths()),
                state.read_text(folder + '.diff'))

    def save_pending_fix(self, number, work):
        """Keeps a fixer's checked copy whose check has not run yet (a stop
        at the money limit), so the fixer is not run again."""
        files.write(os.path.join(self.cycle_dir(number), PENDING_FIX), work)

    def read_pending_fix(self, number):
        """Returns the pending fixer copy (files.Work), or None."""
        return files.read(os.path.join(self.cycle_dir(number), PENDING_FIX),
                          self.paths())

    def report_path(self, number):
        """Returns cycle-<n>/report.md."""
        return os.path.join(self.cycle_dir(number), 'report.md')
