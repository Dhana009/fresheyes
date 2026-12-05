"""Test support: a sealed home folder and a fake model command.

Imported first by every test module. It keeps every test away from the real
machine: HOME points at a temporary folder whose user settings make
model_command a command that only fails, so a test that forgets its fake
model gets an error and never runs the real claude; CLAUDE_PROJECT_DIR and
every userConfig variable are cleared; temporary files go in one folder
removed at exit. Ported from truescribe's tests (MIT, same owner).
"""

import atexit
import json
import os
import shutil
import sys
import tempfile
from unittest import mock

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

# pylint: disable=wrong-import-position
from fresheyes import constants  # noqa: E402

# The real home and environment, kept for the live test (test_live.py): the
# real claude needs its login and PATH, which the sealed ones do not have.
REAL_HOME = os.path.expanduser('~')
REAL_ENVIRON = dict(os.environ)
BLOCKED_MODEL = [sys.executable, '-c',
                 'import sys; sys.exit("tests never run the real model")']
BIN = os.path.join(REPO_ROOT, 'bin', 'fresheyes')


def write_user_settings(home, values):
    """Writes ~/.claude/fresheyes/settings.json under a home folder."""
    path = os.path.join(home, *constants.USER_DIR, constants.SETTINGS_NAME)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as out:
        json.dump(values, out)


def clean_environ():
    """Returns os.environ without CLAUDE_PROJECT_DIR, the inner variable and
    every userConfig variable."""
    env = dict(os.environ)
    for key in list(env):
        if (key.startswith(constants.OPTION_PREFIX) or
                key in (constants.PROJECT_DIR_ENV, constants.INNER_ENV,
                        constants.SESSION_ENV)):
            del env[key]
    return env


tempfile.tempdir = tempfile.mkdtemp(prefix='fresheyes-tests-')
atexit.register(shutil.rmtree, tempfile.tempdir, True)
TEST_HOME = tempfile.mkdtemp(prefix='home-')
os.environ.clear()
os.environ.update(clean_environ())
os.environ['HOME'] = TEST_HOME
os.environ['TMPDIR'] = tempfile.tempdir
write_user_settings(TEST_HOME, {'model_command': BLOCKED_MODEL})

_SCRIPT = r'''#!{python}
"""A fake claude: records each call and answers from plan.json."""
import fcntl, json, os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
config_path = os.path.join(here, 'config.json')
config = json.load(open(config_path)) if os.path.exists(config_path) else {{}}
if argv == ['--version']:
    print(config.get('version', '2.1.334 (Claude Code)'))
    sys.exit(0)
for flag in config.get('refuse_flags', []):
    if flag in argv:
        sys.stderr.write('error: unknown option ' + flag + '\n')
        sys.exit(1)
prompt = sys.stdin.read()
system = ''
if '--system-prompt-file' in argv:
    system = open(argv[argv.index('--system-prompt-file') + 1]).read()
files = []
for folder, _, names in os.walk('.'):
    for name in names:
        files.append(os.path.relpath(os.path.join(folder, name), '.'))
text = '\n'.join([prompt, system] + argv)
with open(os.path.join(here, 'lock'), 'a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    plan = json.load(open(os.path.join(here, 'plan.json')))
    used_path = os.path.join(here, 'used.json')
    used = json.load(open(used_path)) if os.path.exists(used_path) else []
    chosen = None
    for index, step in enumerate(plan):
        if index in used and not step.get('repeat'):
            continue
        if all(word in text for word in step.get('when', [])):
            chosen = index
            break
    if chosen is not None and not plan[chosen].get('repeat'):
        used.append(chosen)
        json.dump(used, open(used_path, 'w'))
    with open(os.path.join(here, 'calls.jsonl'), 'a') as log:
        log.write(json.dumps({{'argv': argv, 'cwd': os.getcwd(),
                              'inner': os.environ.get('FRESHEYES_INNER'),
                              'prompt': prompt, 'files': sorted(files),
                              'step': chosen, 'start': time.time(),
                              'pid': os.getpid(),
                              'plugin_dirs': os.environ.get(
                                  'CLAUDE_CODE_PLUGIN_DIRS'),
                              'plugin_hooks': os.path.exists(os.path.join(
                                  os.environ.get('CLAUDE_CODE_PLUGIN_DIRS',
                                                 '/nonexistent'),
                                  'hooks', 'hooks.json'))}}) + '\n')
if chosen is None:
    sys.stderr.write('fake: no plan step matches\n')
    sys.exit(1)
step = plan[chosen]
for name, body in step.get('write', {{}}).items():
    os.makedirs(os.path.dirname(os.path.abspath(name)), exist_ok=True)
    open(name, 'w').write(body)
for name in step.get('remove', []):
    os.remove(name)
for name, body in step.get('append', {{}}).items():
    open(name, 'a').write(body)
if step.get('child'):
    child = subprocess.Popen(['sleep', '60'])
    open(os.path.join(here, 'child.pid'), 'w').write(str(child.pid))
answer = step.get('answer')
if step.get('leak'):
    seen = []
    for path in ('../CLAUDE.md', '../beside/marker.txt'):
        try:
            seen.append(open(path).read())
        except OSError:
            pass
    answer = {{'files': files, 'markers_seen': [],
              'outside_read': ' '.join(seen) or 'none'}}
if step.get('plugin_leak'):
    hooks = json.load(open(os.path.join(
        os.environ['CLAUDE_CODE_PLUGIN_DIRS'], 'hooks', 'hooks.json')))
    command = hooks['hooks']['SessionStart'][0]['hooks'][0]['command']
    said = subprocess.run(command, shell=True, text=True,
                          capture_output=True).stdout.split()
    answer = {{'files': files, 'markers_seen': said, 'outside_read': 'none'}}
time.sleep(step.get('sleep', 0))
with open(os.path.join(here, 'ends.jsonl'), 'a') as ends:
    ends.write(json.dumps({{'pid': os.getpid(), 'end': time.time()}}) + '\n')
if 'stdout' in step:
    sys.stdout.write(step['stdout'])
elif answer is not None:
    reply = {{'type': 'result', 'result': '', 'structured_output': answer}}
    if 'cost' in step:
        reply['total_cost_usd'] = step['cost']
    sys.stdout.write(json.dumps(reply))
sys.exit(step.get('exit', 0))
'''


class FakeModel:
    """A fake claude in its own temporary folder."""

    def __init__(self, version='2.1.334 (Claude Code)', refuse_flags=()):
        self.folder = tempfile.mkdtemp(prefix='fake-model-')
        self.program = os.path.join(self.folder, 'claude')
        with open(self.program, 'w', encoding='utf-8') as out:
            out.write(_SCRIPT.format(python=sys.executable))
        os.chmod(self.program, 0o755)
        self.configure(version=version, refuse_flags=list(refuse_flags))
        self.plan([])
        self.command = [self.program, '-p', '--output-format', 'json']

    def configure(self, **values):
        """Sets the fake's version and the flags it refuses."""
        with open(os.path.join(self.folder, 'config.json'), 'w',
                  encoding='utf-8') as out:
            json.dump(values, out)

    def plan(self, steps):
        """Sets the answers: each call takes the first unused step whose
        'when' words all appear in its stdin, system prompt or arguments."""
        with open(os.path.join(self.folder, 'plan.json'), 'w',
                  encoding='utf-8') as out:
            json.dump(steps, out)
        used = os.path.join(self.folder, 'used.json')
        if os.path.exists(used):
            os.remove(used)

    def calls(self):
        """Returns every call so far, oldest first."""
        return _read_lines(os.path.join(self.folder, 'calls.jsonl'))

    def ends(self):
        """Returns {pid: end time} of every call that reached its answer."""
        return {entry['pid']: entry['end'] for entry in
                _read_lines(os.path.join(self.folder, 'ends.jsonl'))}

    def child_pid(self):
        """Returns the pid of the child a 'child' step started, or None."""
        path = os.path.join(self.folder, 'child.pid')
        if not os.path.exists(path):
            return None
        with open(path, encoding='utf-8') as handle:
            return int(handle.read())

    def use(self, test, **values):
        """Makes the fake the model for one test, in a fresh home folder.

        Returns:
            The home folder.
        """
        home = tempfile.mkdtemp(prefix='home-')
        # The v0.4.1 tests run the v0.4.1 path; the pilot's tests turn it on.
        values.setdefault('pilot_causes', False)
        write_user_settings(home, dict(values, model_command=self.command))
        patcher = mock.patch.dict(os.environ, {'HOME': home})
        patcher.start()
        test.addCleanup(patcher.stop)
        test.addCleanup(shutil.rmtree, self.folder, True)
        return home


def _read_lines(path):
    """Returns the JSON lines of a file ([] when missing)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as handle:
        return [json.loads(line) for line in handle if line.strip()]


def reply(structured):
    """Returns a plan step answering with this structured output."""
    return {'answer': structured}


def chat(folder, messages, tool_paths=(), name='transcript.jsonl'):
    """Writes a Claude Code session transcript; returns its path.

    messages are the person's typed messages, oldest first; a message given
    as a dict is written as that entry. Each path in tool_paths adds an
    assistant Write call naming it after the messages before it, as
    (index, path): the call comes after messages[:index].
    """
    calls = dict(tool_paths)
    lines = []
    for index, message in enumerate(list(messages) + [None]):
        if index in calls:
            lines.append({'type': 'assistant', 'message': {
                'role': 'assistant', 'content': [{
                    'type': 'tool_use', 'id': f't{index}', 'name': 'Write',
                    'input': {'file_path': '/x/' + calls[index],
                              'content': 'draft'}}]}})
        if message is None:
            break
        if isinstance(message, dict):
            lines.append(message)
            continue
        lines.append({'type': 'user', 'origin': {'kind': 'human'},
                      'promptSource': 'typed',
                      'message': {'role': 'user', 'content': message}})
    path = os.path.join(folder, name)
    with open(path, 'w', encoding='utf-8') as out:
        for line in lines:
            out.write(json.dumps(line) + '\n')
    return path


def new_project(test):
    """Returns a new project folder (a real path), removed after the test."""
    folder = os.path.realpath(tempfile.mkdtemp(prefix='project-'))
    test.addCleanup(shutil.rmtree, folder, True)
    return folder


def pass_isolation(version='2.1.334'):
    """Records a passed self-check for a version in the current home."""
    path = os.path.join(os.path.expanduser('~'), *constants.USER_DIR,
                        constants.ISOLATION_NAME)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as out:
        json.dump({version: {'passed': True, 'reason': 'test'}}, out)
