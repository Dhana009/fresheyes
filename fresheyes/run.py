"""Starts model processes: the command, the run folder, the deadline.

Ported from truescribe's model.py (MIT, same owner): its process group per
process, its kill of the whole group, its inner variable and its reply
parsing, so the bugs it fixed stay fixed (spec.md, The processes code starts).

Every model step is one process, started by code, never by a model:

    <model_command> --safe-mode --no-session-persistence
        --json-schema <schema> --system-prompt-file <prompt>
        --tools Read,Grep,Glob --disallowedTools 'mcp__*' --max-turns <n>
        --model <model> --effort <effort> --settings <run folder>/scope.json

The run folder is a new folder under <tmp>/fresheyes-runs/ holding only the
copies the process may read; it is the working folder. The card goes on
stdin; FRESHEYES_INNER=1 is set; the process runs in its own process group,
which is killed at deadline_s.
"""

import concurrent.futures
import dataclasses
import json
import os
import secrets
import shlex
import shutil
import signal
import string
import subprocess
import sys
import threading
from typing import Optional

from fresheyes import constants
from fresheyes import schema as schema_lib
from fresheyes import settings as settings_lib
from fresheyes import state

_RESULT_KEY = 'structured_output'
# Run folder names: random hex (make_run_folder); a name made by anything
# else in <tmp>/fresheyes-runs/ starts with one of _FIRST_CHARS. Lowercase
# only: a case-blind file system must not let 'A*' name our own 'a...'.
_NAME_BYTES = 8
_HEX = '0123456789abcdef'
_FIRST_CHARS = string.ascii_lowercase + string.digits + '._-'
_SCOPE_NAME = 'scope.json'
_ERROR_EXCERPT = 300
_END_SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
# The processes running now, so a hook ended early can stop them.
_RUNNING = set()
_RUNNING_LOCK = threading.Lock()


@dataclasses.dataclass
class Job:
    """One model process to run.

    Attributes:
        step: One of constants.STEPS.
        card: The card, a dict, sent on stdin as JSON.
        schema: The answer's JSON schema, a dict.
        prompt_file: The system prompt file's absolute path.
        run_folder: The working folder (make_run_folder()).
        perspective: The discovery perspective, for per-perspective settings.
        edit_paths: The run-folder-relative paths the fixer may edit.
        label: A name for the report (which process this was).
        edit_texts: {edit path: the text the fixer's copy starts from};
            written again before every try, so a retry never starts from a
            failed try's half-edited copy. None: left as they are.
        env: Variables added to the process's environment (the
            self-check's plugin marker), or None.
    """
    step: str
    card: dict
    schema: dict
    prompt_file: str
    run_folder: str
    perspective: Optional[str] = None
    edit_paths: tuple = ()
    label: str = ''
    edit_texts: Optional[dict] = None
    env: Optional[dict] = None
    max_budget_usd: Optional[float] = None


@dataclasses.dataclass
class Outcome:
    """What one job ended with: an answer, or an error; its tries, the
    tokens it used, its cost in USD (total_cost_usd, summed over the tries
    that reported one) and how many tries reported no cost."""
    answer: Optional[dict]
    error: Optional[str]
    tries: int = 1
    tokens: int = 0
    cost: float = 0.0
    cost_missing: int = 0


def base_command(value):
    """Returns the setting model_command as a list of words.

    Raises:
        ValueError: it is neither a list of strings nor one string, or empty.
    """
    if isinstance(value, str):
        words = shlex.split(value)
    elif isinstance(value, list) and all(isinstance(w, str) for w in value):
        words = list(value)
    else:
        raise ValueError('model_command must be a list of strings, such as '
                         '["claude", "-p", "--output-format", "json"]')
    if not words:
        raise ValueError('model_command is empty')
    return words


def check_effort(effort):
    """Raises ValueError for an effort above the owner's cap (high)."""
    if effort not in constants.EFFORT_ORDER:
        raise ValueError(f'unknown effort {effort!r}')
    if (constants.EFFORT_ORDER.index(effort) >
            constants.EFFORT_ORDER.index(constants.EFFORT_CAP)):
        raise ValueError(f'effort {effort!r} is above the cap '
                         f'{constants.EFFORT_CAP!r}')


def make_run_folder():
    """Returns a new, empty run folder under <tmp>/fresheyes-runs/.

    Its name is 16 lowercase hex digits, as is every run folder's, so the
    deny list can name every run folder made later beside it
    (later_patterns()).
    """
    root = state.runs_root()
    os.makedirs(root, exist_ok=True)
    while True:
        path = os.path.join(root, secrets.token_hex(_NAME_BYTES))
        try:
            os.mkdir(path, 0o700)
        except FileExistsError:
            continue
        return os.path.realpath(path)


def later_patterns(run_folder):
    """Returns glob patterns naming every run folder that may be made later
    beside this one, but never this one.

    beside_paths() names only what exists when the process starts; another
    review or session can make a run folder after that. Every run folder's
    name is hex (make_run_folder()), so for each place in this folder's name
    a pattern names the names that differ from it first there: any other
    first character, then any other hex digit.
    """
    root = os.path.realpath(state.runs_root())
    real = os.path.realpath(run_folder)
    if not real.startswith(root + os.sep):
        return []
    name = real[len(root) + 1:].split(os.sep)[0]
    patterns = []
    for index, char in enumerate(name):
        chars = _FIRST_CHARS if index == 0 else _HEX
        patterns.extend(f'{root}/{name[:index]}{other}*' for other in chars
                        if other != char)
    return patterns


def remove_run_folder(folder):
    """Removes a run folder and its prompt file beside it, quietly."""
    shutil.rmtree(folder, ignore_errors=True)
    try:
        os.remove(folder + '.prompt.md')
    except OSError:
        pass


def copy_text(run_folder, relative, text):
    """Writes one copy into a run folder under its relative path.

    Raises:
        ValueError: the relative path climbs out of the run folder.
    """
    relative = state.target_path(relative)
    path = os.path.join(run_folder, *relative.split('/'))
    state.write_text(path, text)
    return path


def copy_work(run_folder, work, prefix=''):
    """Copies every file of a work (files.Work) into a run folder under its
    project-relative path, after an optional prefix ('previous/')."""
    for path in work.paths:
        if path in work.texts:
            copy_text(run_folder, prefix + path, work.texts[path])
        else:
            relative = state.target_path(prefix + path)
            state.write_bytes(os.path.join(run_folder, *relative.split('/')),
                              work.binary[path])


def beside_paths(run_folder):
    """Returns every path beside the run folder's own path, from / down.

    Read tools ask no permission anywhere (phase 1's real self-check read a
    CLAUDE.md above the run folder and a file in a folder beside it), so the
    deny list names, at each level from / to the run folder, every entry
    that is not on the way to it. A link that leads to a folder on the way
    (such as /var on macOS) is left out, so the run folder stays readable.
    """
    real = os.path.realpath(run_folder)
    parts = [part for part in real.split(os.sep) if part]
    chain = set()
    current = os.sep
    for part in parts:
        current = os.path.join(current, part)
        chain.add(current)
    paths = []
    current = os.sep
    for part in parts:
        try:
            entries = sorted(os.listdir(current))
        except OSError:
            entries = []
        for entry in entries:
            if entry == part:
                continue
            full = os.path.join(current, entry)
            if os.path.realpath(full) in chain:
                continue
            paths.append(full)
        current = os.path.join(current, part)
    return paths


def _read_rules(path):
    """Returns the deny rules for reading one path and all below it."""
    return [f'Read(/{path})', f'Read(/{path}/**)']


def scope_rules(project_root, edit_paths=(), run_folder=None):
    """Returns scope.json's contents for one process.

    Read tools ask no permission, inside the working folder or out of it, so
    the bound is a deny list: no reads of the project folder, the home
    folder, anything beside the run folder's path (beside_paths()), or any
    run folder made after it (later_patterns()); no
    edits or writes in the project or the home folder. The fixer may edit
    its one copy, and nothing else.

    Args:
        project_root: The project's root folder.
        edit_paths: The fixer's copies, absolute paths.
        run_folder: The process's run folder, or None.
    """
    folders = []
    for folder in (project_root, os.path.expanduser('~')):
        if folder:
            real = os.path.realpath(folder)
            if real not in folders:
                folders.append(real)
    deny = []
    for folder in folders:
        for tool in ('Read', 'Edit', 'Write'):
            deny.append(f'{tool}(/{folder}/**)')
    if run_folder:
        for path in beside_paths(run_folder) + later_patterns(run_folder):
            deny.extend(_read_rules(path))
    if len(deny) > constants.MAX_DENY_RULES:
        raise ValueError(f'{len(deny)} paths beside the run folder '
                         f'{run_folder}; at most {constants.MAX_DENY_RULES}')
    rules = {'deny': deny}
    if edit_paths:
        rules['allow'] = [f'Edit(/{os.path.realpath(path)})'
                          for path in edit_paths]
    return {'permissions': rules}


def write_scope(run_folder, project_root, edit_paths=()):
    """Writes <run folder>/scope.json and returns its path."""
    path = os.path.join(run_folder, _SCOPE_NAME)
    state.write_json(path, scope_rules(project_root, edit_paths, run_folder))
    return path


def command(job, settings, project_root):
    """Returns the full command line for one job, writing its scope.json.

    Raises:
        ValueError: a bad model_command, or an effort above the cap.
    """
    conf = settings_lib.step(settings, job.step, job.perspective)
    effort = conf.get('effort', 'medium')
    check_effort(effort)
    edit_abs = [os.path.join(job.run_folder, *path.split('/'))
                for path in job.edit_paths]
    scope = write_scope(job.run_folder, project_root, edit_abs)
    tools = constants.FIXER_TOOLS if job.edit_paths else constants.READ_TOOLS
    words = base_command(settings['model_command']) + [
        '--safe-mode',
        '--no-session-persistence',
        '--json-schema', json.dumps(job.schema),
        '--system-prompt-file', os.path.abspath(job.prompt_file),
        '--tools', tools,
        '--disallowedTools', 'mcp__*',
        '--max-turns', str(settings['max_turns']),
    ]
    if conf.get('model'):
        words += ['--model', conf['model']]
    words += ['--effort', effort, '--settings', scope]
    if job.max_budget_usd is not None:
        words += ['--max-budget-usd', f'{job.max_budget_usd:.4f}']
    return words


def _excerpt(text):
    """Returns the last words of a process's output, for an error line."""
    text = (text or '').strip()
    return text[-_ERROR_EXCERPT:] if text else 'no output'


def parse(stdout):
    """Returns the process's JSON reply as a dict, or None if unreadable.

    The reply is one JSON object; if other lines came first, the last line
    is tried on its own.
    """
    candidates = [stdout]
    lines = [line for line in stdout.splitlines() if line.strip()]
    if lines:
        candidates.append(lines[-1])
    for candidate in candidates:
        try:
            reply = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(reply, dict):
            return reply
    return None


def kill_group(process):
    """Kills the process and everything it started (its process group)."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except OSError:
        try:
            process.kill()
        except OSError:
            pass


def _end_early(signum, frame):
    """Signal handler: kills every running process group, then exits."""
    del frame  # unused
    with _RUNNING_LOCK:
        running = list(_RUNNING)
    for process in running:
        kill_group(process)
    sys.exit(128 + signum)


def stop_children_on_exit():
    """Makes a hook ended early take its model processes with it."""
    for signum in _END_SIGNALS:
        signal.signal(signum, _end_early)


def run_one(job, settings, project_root):
    """Runs one try of one job.

    Returns:
        Outcome(answer, None) when the process answered inside its schema,
        else Outcome(None, a reason in plain words). Never raises.
    """
    deadline = settings['deadline_s']
    try:
        words = command(job, settings, project_root)
        env = dict(os.environ)
        env.update(job.env or {})
        env[constants.INNER_ENV] = constants.INNER_VALUE
        process = subprocess.Popen(  # pylint: disable=consider-using-with
            words, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, cwd=job.run_folder, env=env,
            encoding='utf-8', errors='replace', start_new_session=True)
    except Exception as error:  # pylint: disable=broad-exception-caught
        return Outcome(None, f'the process could not be started: {error}')
    with _RUNNING_LOCK:
        _RUNNING.add(process)
    try:
        stdout, stderr = process.communicate(json.dumps(job.card),
                                             timeout=deadline)
    except subprocess.TimeoutExpired:
        kill_group(process)
        process.communicate()
        return Outcome(None, f'no answer within {deadline} seconds',
                       cost_missing=1)
    finally:
        kill_group(process)
        with _RUNNING_LOCK:
            _RUNNING.discard(process)
    reply = parse(stdout)
    cost = reply.get('total_cost_usd') if reply else None
    spent = ({'cost': float(cost)} if isinstance(cost, (int, float)) and
             not isinstance(cost, bool) else {'cost_missing': 1})
    if process.returncode != 0:
        return Outcome(None, f'exited with code {process.returncode}: '
                             f'{_excerpt(stderr or stdout)}', **spent)
    if reply is None:
        return Outcome(None, f'the reply is not JSON: {_excerpt(stdout)}',
                       **spent)
    tokens = _tokens(reply)
    answer = reply.get(_RESULT_KEY)
    if answer is None:
        return Outcome(None, 'no structured answer: '
                             f'{_excerpt(str(reply.get("result", "")))}',
                       tokens=tokens, **spent)
    wrong = schema_lib.errors(answer, job.schema)
    if wrong:
        return Outcome(None, 'the answer is outside its schema: ' +
                       '; '.join(wrong[:5]), tokens=tokens, **spent)
    return Outcome(answer, None, tokens=tokens, **spent)


def _tokens(reply):
    """Returns the tokens a reply says it used (input, output and cache)."""
    usage = reply.get('usage') or {}
    total = 0
    for key in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens',
                'cache_read_input_tokens'):
        value = usage.get(key)
        if isinstance(value, int):
            total += value
    return total


def run_with_retries(job, settings, project_root, fits=None):
    """Runs a job, again up to retries times while it fails.

    Args:
        job: The Job.
        settings: The cycle's settings.
        project_root: The project root.
        fits: Called before each retry; a retry starts only when it returns
            True (the hook's time budget). None: always.
    """
    tries = 1 + max(0, int(settings.get('retries', 0)))
    outcome = Outcome(None, 'not run', 0)
    used = 0
    cost = 0.0
    missing = 0
    for attempt in range(1, tries + 1):
        if attempt > 1 and fits is not None and not fits():
            outcome.error = f'{outcome.error}; no time left for a retry'
            break
        for path, text in (job.edit_texts or {}).items():
            copy_text(job.run_folder, path, text)
        outcome = run_one(job, settings, project_root)
        used += outcome.tokens
        cost += outcome.cost
        missing += outcome.cost_missing
        outcome.tries = attempt
        if outcome.error is None:
            break
    outcome.tokens = used
    outcome.cost = cost
    outcome.cost_missing = missing
    return outcome


def run_all(jobs, settings, project_root, parallel=None, fits=None):
    """Runs jobs, at most parallel at once, each with its retries.

    Args:
        jobs: A list of Job.
        settings: The cycle's settings.
        project_root: The project's root folder (for the deny rules).
        parallel: How many at once; settings['parallel'] when None.
        fits: See run_with_retries.

    Returns:
        A list of Outcome, in the order of jobs.
    """
    if not jobs:
        return []
    width = max(1, int(parallel or settings.get('parallel', 1)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=width) as pool:
        futures = [pool.submit(run_with_retries, job, settings, project_root,
                               fits) for job in jobs]
        return [future.result() for future in futures]
