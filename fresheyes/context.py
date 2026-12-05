"""What one review call works with, and the helpers every round shares.

A Context holds the target's store, its text as the call found it, whether
the automatic review hook started the call (its processes then run each wave
at once, within the hook's time budget), and the lines the report gathers.
"""

import copy
import hashlib
import json
import os

from fresheyes import files
from fresheyes import learn
from fresheyes import measure
from fresheyes import money
from fresheyes import run as run_lib
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import states

_SCHEMAS = os.path.join('fresheyes', 'schemas')


def schema(step):
    """Returns a step's answer schema."""
    path = os.path.join(settings_lib.plugin_root(), _SCHEMAS,
                        f'{step.replace("_", "-")}.json')
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def settings_hash(settings):
    """Returns a short fingerprint of a cycle's settings."""
    text = json.dumps(settings, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def text_hash(text):
    """Returns a fingerprint of a text."""
    return hashlib.sha256((text or '').encode()).hexdigest()


class Context:
    """What one review call works with.

    Attributes:
        store: The review's Store.
        work: The work's files as the call found them (files.Work).
        from_hook: Whether the automatic review hook started the call.
        budget: A function of deadline_s returning whether one more wave (or
            retry) of processes fits the hook's time limit, or None.
        notes, proposals, changes, dropped: Lines for the report and output.
    """

    def __init__(self, store, work, from_hook=False, budget=None):
        self.store = store
        self.work = work if work is not None else empty(store)
        self.from_hook = from_hook
        self.budget = budget
        self.request = (None, None)
        self.money_cycle = None
        self.money_stop = False
        self.notes = []
        self.proposals = []
        self.changes = []
        self.dropped = []

    def parallel(self, settings):
        """Returns how many processes run at once: all of a wave at once
        when the hook started the review (spec.md, Automatic review)."""
        if self.from_hook:
            if settings['parallel'] != settings['max_runs']:
                note = ('the automatic review ran each wave of processes at '
                        f'once (parallel {settings["parallel"]} is not used '
                        'by the hook)')
                if note not in self.notes:
                    self.notes.append(note)
            return settings['max_runs']
        return settings['parallel']

    def fits(self, settings):
        """Returns whether one more wave or retry fits the time budget."""
        return self.budget is None or self.budget(settings['deadline_s'])

    def reread(self):
        """Reads the work again; returns it (empty files if unreadable)."""
        self.work = self.store.read_work() or empty(self.store)
        return self.work


def empty(store):
    """Returns the work with every file empty (it could not be read)."""
    return files.Work(store.paths(), {path: '' for path in store.paths()},
                      {})


def run_jobs(context, jobs, settings, keep=None, cycle=None, phase=None):
    """Runs one wave of jobs, removing their run folders after.

    When the automatic review hook runs the wave, the cycle is first written
    as the incomplete round it would be if the hook were killed now (phase),
    so a killed hook leaves an incomplete round, never a half-written one;
    the round's normal end overwrites it.

    Args:
        context: The Context.
        jobs: The jobs.
        settings: The cycle's settings.
        keep: Called with the outcomes before the folders are removed, to
            read what a process left in its folder (the fixer's copy).
        cycle: The cycle, for the hook's pending mark.
        phase: What a rerun would start from, for the pending mark.

    Returns:
        The outcomes, or None when the hook's time budget has no room for
        the wave (the round is then incomplete).
    """
    try:
        if not context.fits(settings):
            context.notes.append('the hook\'s time limit had no room for '
                                 'another wave of processes')
            return None
        if not _within_money(context, jobs):
            return None
        if context.from_hook and cycle is not None and phase is not None:
            pending = copy.deepcopy(cycle)
            _mark_incomplete(pending, phase, False)
            context.store.write_cycle(pending)
        outcomes = run_lib.run_all(jobs, settings,
                                   context.store.project_root,
                                   context.parallel(settings),
                                   lambda: context.fits(settings))
        context.store.spend(outcomes, jobs)
        if keep is not None:
            keep(outcomes)
        return outcomes
    finally:
        for job in jobs:
            run_lib.remove_run_folder(job.run_folder)


def _within_money(context, jobs):
    """Returns whether the wave may start under the money limit, giving each
    job its share of what is left; at or over the limit, notes the stop."""
    cycle = context.money_cycle
    if cycle is None or not jobs:
        return True
    most = money.limit(context.store, cycle)
    if most is None:
        return True
    left = most - money.spent(context.store, cycle['cycle'])
    if left <= 0:
        context.money_stop = True
        note = (f'money limit reached: USD {most - left:.2f} spent of '
                f'{most:.2f}; no step was started')
        if note not in context.notes:
            context.notes.append(note)
        return False
    for job in jobs:
        job.max_budget_usd = left / len(jobs)
    return True


def money_wait(context, cycle):
    """After a stop at the money limit: the cycle waits for the person
    (money_limit), keeping the state to go back to and what it spent."""
    if not context.money_stop or cycle['state'] in states.ENDED or \
            cycle['state'] == states.WAITING:
        return
    cycle['money_state'] = cycle['state']
    states.wait(cycle, 'money_limit', state.now())
    context.store.write_cycle(cycle)
    record(context.store, cycle, {})


def money_resume(context, cycle):
    """A cycle waiting at the money limit goes back to where it stopped when
    what it spent is now under the (raised) limit.

    Returns:
        Whether it went on.
    """
    most = money.limit(context.store, cycle)
    if most is not None and money.spent(context.store,
                                        cycle['cycle']) >= most:
        context.notes.append(f'still at the money limit (USD {most:.2f}); '
                             'raise money_limit_usd to go on')
        return False
    cycle['state'] = cycle.pop('money_state', None) or states.FIXING
    cycle['waiting_reason'] = None
    context.store.write_cycle(cycle)
    return True


def record(store, cycle, values, ended_by=None):
    """Appends one round record to reviews.jsonl, with what its processes
    spent; the cycle's first record in an ended state also writes its
    cycle_end line to the log (measure.py)."""
    ended_before = any(one.get('cycle') == cycle['cycle'] and
                       one.get('state') in states.ENDED
                       for one in store.records())
    entry = {'cycle': cycle['cycle'], 'round': cycle['round'],
             'settings_hash': cycle['settings_hash'], 'fixed': [],
             'not_fixed': [], 'failed_repairs': {}, 'change_findings': [],
             'late_finds': [], 'state': cycle['state'],
             'ended_by': ended_by, 'tokens': 0, 'time': state.now()}
    entry.update(store.take_spent())
    entry.update(values)
    store.append_record(entry)
    if cycle['state'] in states.ENDED and not ended_before:
        measure.cycle_end(store, cycle)
        learn.start(store, cycle)


def incomplete(context, cycle, phase, causes, tokens=0, fixer_budget=False):
    """A round that could not finish: its answers are discarded and the round
    number does not move; incomplete_limit times in a row go to the person
    (fixer_budget when each try was a fixer copy over max_lines).

    Args:
        context: The Context.
        cycle: The cycle.
        phase: What a rerun starts from: finding, fixing or checking.
        causes: Lines saying what failed.
        tokens: Tokens the failed round used.
        fixer_budget: Whether this try failed on the fixer's size budget.
    """
    if context.money_stop:
        # Stopped at the money limit: not a failed try; money_wait (the
        # controller) makes the cycle wait, and a rerun starts from phase.
        cycle['resume'] = phase
        cycle['state'] = states.INCOMPLETE
        context.store.write_cycle(cycle)
        record(context.store, cycle, {'tokens': tokens})
        return
    _mark_incomplete(cycle, phase, fixer_budget)
    context.notes.extend(f'incomplete: {cause}' for cause in causes)
    context.store.write_cycle(cycle)
    record(context.store, cycle, {'tokens': tokens})


def _mark_incomplete(cycle, phase, fixer_budget):
    """Moves a cycle to incomplete, or to the person at incomplete_limit."""
    cycle['incomplete_tries'] += 1
    cycle['incomplete_causes'].append('fixer_budget' if fixer_budget
                                      else 'reviewers_failed')
    cycle['resume'] = phase
    if cycle['incomplete_tries'] >= cycle['settings']['incomplete_limit']:
        tries = cycle['incomplete_causes'][-cycle['incomplete_tries']:]
        reason = ('fixer_budget' if all(one == 'fixer_budget'
                                        for one in tries)
                  else 'reviewers_failed')
        states.wait(cycle, reason, state.now())
    else:
        cycle['state'] = states.INCOMPLETE
