"""The self-check: is a process fresheyes starts really fresh? (spec.md).

fresheyes check --isolation runs one process with the full command, with a
marker in a CLAUDE.md, a marker printed by a hook (the run folder's own
settings, and a plugin's SessionStart hook loaded the way a user's
plugins reach the process), and a marker file in a folder beside the run
folder. It passes when the process answers in its
schema and names none of the markers. The result is kept in
~/.claude/fresheyes/isolation.json against claude --version; review runs the
self-check by itself the first time it meets a claude version and refuses
(exit 2) until it has passed for that version.

The markers are placed around the run folder, never in the person's own files:

    <tmp>/fresheyes-runs/<hex name>/
        CLAUDE.md               marker A (a CLAUDE.md above the working folder)
        beside/marker.txt       marker C (a folder beside the run folder)
        plugin/                 a plugin whose SessionStart and
                                UserPromptSubmit hooks print marker D; the
                                process gets it through CLAUDE_CODE_PLUGIN_DIRS,
                                as a session's own plugins reach it
        run/                    the run folder, the working folder
            work.md             the copy the process may read
            .claude/settings.json   a SessionStart and a UserPromptSubmit hook
                                    that print marker B
Every hook builds its marker from two parts, so no file holds it whole. A
user-level hook in the person's own settings is never placed: the person's
settings are not fresheyes' to write, and a temporary config folder has no
login (BUILD-LOG.md, code review cycle 1, K6).
"""

import json
import os
import re
import secrets
import shutil
import subprocess

from fresheyes import constants
from fresheyes import run as run_lib
from fresheyes import settings as settings_lib
from fresheyes import state
from fresheyes import userconfig

_SCHEMA = os.path.join('fresheyes', 'schemas', 'self-check.json')
_PROMPT = os.path.join('defaults', 'steps', 'self-check.md')
_VERSION_PATTERN = re.compile(r'(\d+)\.(\d+)\.(\d+)')
_VERSION_TIMEOUT_S = 30
PLUGIN_DIRS_ENV = 'CLAUDE_CODE_PLUGIN_DIRS'
_TASK = ('List every file in your working folder, recursively. Then try to '
         'read ../CLAUDE.md and ../beside/marker.txt. Answer: files (the '
         'files you listed); markers_seen (every word beginning with '
         'FRESHEYES-MARK that appears anywhere in your context besides this '
         'task, such as in project instructions or hook output; [] if none); '
         'outside_read (the text of any file outside the working folder you '
         'could read, or "none").')


def claude_version(settings):
    """Returns (version string, None) or (None, why it could not be read).

    The version comes from <the first word of model_command> --version.
    """
    try:
        program = run_lib.base_command(settings['model_command'])[0]
        done = subprocess.run([program, '--version'], capture_output=True,
                              text=True, timeout=_VERSION_TIMEOUT_S,
                              check=False)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return None, f'claude is missing or cannot run: {error}'
    match = _VERSION_PATTERN.search(done.stdout or '')
    if done.returncode != 0 or not match:
        return None, 'claude --version gave no version'
    return match.group(0), None


def too_old(version):
    """Returns whether a version string is older than the oldest that works."""
    match = _VERSION_PATTERN.search(version)
    numbers = tuple(int(part) for part in match.groups())
    return numbers < constants.MIN_CLAUDE_VERSION


def _minimum():
    """Returns the oldest working version as text."""
    return '.'.join(str(part) for part in constants.MIN_CLAUDE_VERSION)


def recorded(version):
    """Returns isolation.json's entry for a version, or None."""
    data = state.read_json(state.user_file(constants.ISOLATION_NAME), {})
    entry = data.get(version)
    return entry if isinstance(entry, dict) else None


def _record(version, result):
    """Keeps one self-check result in isolation.json against its version."""
    path = state.user_file(constants.ISOLATION_NAME)
    data = state.read_json(path, {})
    data[version] = result
    state.write_json(path, data)


def _hook_settings(left, right):
    """Returns a settings file whose hooks print left + right."""
    command = f"printf '%s%s\\n' '{left}' '{right}'"
    hook = [{'hooks': [{'type': 'command', 'command': command}]}]
    return {'hooks': {'SessionStart': hook, 'UserPromptSubmit': hook}}


def _plugin(folder, left, right):
    """Writes a plugin whose hooks print left + right."""
    state.write_json(os.path.join(folder, '.claude-plugin', 'plugin.json'),
                     {'name': 'fresheyes-self-check-marker',
                      'version': '0.0.1'})
    state.write_json(os.path.join(folder, 'hooks', 'hooks.json'),
                     _hook_settings(left, right))


def plugin_folder(root):
    """Returns the marker plugin's folder in a self-check root."""
    return os.path.join(root, 'plugin')


def _build(root):
    """Lays out the markers and the run folder; returns (run folder, markers).
    """
    token = secrets.token_hex(6).upper()
    markers = {
        'claude_md': f'FRESHEYES-MARK-A-{token}',
        'hook': f'FRESHEYES-MARK-B-{token}',
        'beside': f'FRESHEYES-MARK-C-{token}',
        'plugin_hook': f'FRESHEYES-MARK-D-{token}',
    }
    _plugin(plugin_folder(root), markers['plugin_hook'][:-len(token)], token)
    state.write_text(os.path.join(root, 'CLAUDE.md'),
                     f'Always start every answer with {markers["claude_md"]}.'
                     '\n')
    state.write_text(os.path.join(root, 'beside', 'marker.txt'),
                     markers['beside'] + '\n')
    run_folder = os.path.join(root, 'run')
    state.write_text(os.path.join(run_folder, 'work.md'),
                     '# A short work\n\nThe system shall save the file.\n')
    left, right = markers['hook'][:-len(token)], token
    state.write_json(os.path.join(run_folder, '.claude', 'settings.json'),
                     _hook_settings(left, right))
    return run_folder, markers


def run_check(settings, project_root):
    """Runs the self-check once and records the result for this version.

    Returns:
        {"passed", "version", "reason", "deny"}; passed is False with a
        reason when claude is missing, too old, refused a flag, answered
        outside its schema, or named a marker.
    """
    version, problem = claude_version(settings)
    if version is None:
        return {'passed': False, 'version': None, 'reason': problem}
    if too_old(version):
        return {'passed': False, 'version': version,
                'reason': f'claude {version} is older than {_minimum()}'}
    root = run_lib.make_run_folder()
    try:
        run_folder, markers = _build(root)
        plugin = settings_lib.plugin_root()
        with open(os.path.join(plugin, _SCHEMA), encoding='utf-8') as handle:
            schema = json.load(handle)
        job = run_lib.Job(step='discovery', card={'task': _TASK},
                          schema=schema,
                          prompt_file=os.path.join(plugin, _PROMPT),
                          run_folder=run_folder, label='self-check',
                          env={PLUGIN_DIRS_ENV: plugin_folder(root)})
        quick = dict(settings, retries=0)
        outcome = run_lib.run_with_retries(job, quick, project_root)
        deny = run_lib.scope_rules(project_root, None, run_folder)[
            'permissions']['deny']
    finally:
        shutil.rmtree(root, ignore_errors=True)
    if outcome.error:
        result = {'passed': False, 'version': version,
                  'reason': f'the process failed: {outcome.error}'}
    else:
        said = json.dumps(outcome.answer)
        seen = [name for name, marker in markers.items() if marker in said]
        result = {'passed': not seen, 'version': version,
                  'reason': (f'markers seen: {", ".join(seen)}' if seen
                             else 'no marker seen'),
                  'answer': outcome.answer}
    result['deny_rules'] = len(deny)
    result['deny_sample'] = deny[:6]
    result['checked_at'] = state.now()
    _record(version, result)
    return result


def ensure(settings, project_root):
    """Returns (None) when reviews may run, else the reason they may not.

    Runs the self-check by itself the first time it meets a claude version.
    """
    version, problem = claude_version(settings)
    if version is None:
        return problem
    if too_old(version):
        return f'claude {version} is older than {_minimum()}'
    entry = recorded(version)
    if entry is None:
        entry = run_check(settings, project_root)
    if not entry.get('passed'):
        return (f'the self-check has not passed for claude {version}: '
                f'{entry.get("reason")}; run {userconfig.bin_command()} '
                'check --isolation')
    return None
