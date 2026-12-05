"""The front door: fresheyes <command> prints one JSON object (spec.md).

Exit codes: 0 passed or nothing to do; 1 the author has work (fixing,
incomplete); 3 with the person (waiting_for_person, closed_unresolved);
2 an error.
"""

import argparse
import json
import os
import sys

from fresheyes import add_kind
from fresheyes import check
from fresheyes import constants
from fresheyes import controller
from fresheyes import learn
from fresheyes import project
from fresheyes import register
from fresheyes import selfcheck
from fresheyes import sessions
from fresheyes import settings as settings_lib
from fresheyes import weekly


class _Parser(argparse.ArgumentParser):
    """An argument parser that raises instead of printing and exiting."""

    def error(self, message):
        raise ValueError(message)


def _parser():
    """Returns the command line's parser."""
    parser = _Parser(prog='fresheyes', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True)
    review = commands.add_parser('review', add_help=False)
    review.add_argument('target', nargs='?')
    review.add_argument('--request')
    review.add_argument('--work', action='append')
    review.add_argument('--ask')
    review.add_argument('--level')
    review.add_argument('--why')
    review.add_argument('--check', action='append', dest='checks')
    review.add_argument('--fixer')
    review.add_argument('--name')
    review.add_argument('--model', action='append', dest='models')
    review.add_argument('--effort', action='append', dest='efforts')
    decide = commands.add_parser('decide', add_help=False)
    decide.add_argument('target')
    decide.add_argument('finding')
    decide.add_argument('mark', choices=('fix', 'contest'))
    decide.add_argument('--evidence')
    rechecking = commands.add_parser('recheck', add_help=False)
    rechecking.add_argument('target')
    rechecking.add_argument('--fixed', action='append', required=True)
    status = commands.add_parser('status', add_help=False)
    status.add_argument('target', nargs='?')
    status.add_argument('--stats', action='store_true')
    checking = commands.add_parser('check', add_help=False)
    checking.add_argument('--isolation', action='store_true')
    reporting = commands.add_parser('report', add_help=False)
    reporting.add_argument('--days', type=int)
    learning = commands.add_parser('learned', add_help=False)
    learning.add_argument('target')
    learning.add_argument('--source')
    learning.add_argument('--test')
    learning.add_argument('--none', action='store_true')
    learning.add_argument('--why')
    registering = commands.add_parser('register', add_help=False)
    registering.add_argument('folder')
    adding = commands.add_parser('add-kind', add_help=False)
    adding.add_argument('--name', required=True)
    adding.add_argument('--paths', action='append', required=True)
    adding.add_argument('--check', action='append', dest='checks',
                        required=True)
    adding.add_argument('--level')
    adding.add_argument('--project', action='store_true')
    return parser


def _print(data):
    """Prints one JSON object."""
    sys.stdout.write(json.dumps(data, ensure_ascii=False) + '\n')


def _review(args, project_root):
    """fresheyes review <id> [--request FILE], or review --work PATH...
    [--ask TEXT] [--request FILE] [--level L] [--why TEXT] [--check LINE...]
    [--fixer author] [--name NAME] [--model ROLE=MODEL...]
    [--effort ROLE=EFFORT...]."""
    options = {key: getattr(args, key) for key in
               ('work', 'ask', 'level', 'why', 'checks', 'fixer', 'name',
                'models', 'efforts')}
    options['session'] = os.environ.get(constants.SESSION_ENV)
    return controller.review(project_root, args.target, args.request,
                             options=options,
                             transcript=sessions.transcript(
                                 options['session']))


def _decide(args, project_root):
    """fresheyes decide <target> <finding> fix|contest [--evidence TEXT]."""
    return controller.decide(project_root, args.target, args.finding,
                             args.mark, args.evidence)


def _recheck(args, project_root):
    """fresheyes recheck <target> --fixed <finding id> [--fixed ...]."""
    return controller.recheck(project_root, args.target, args.fixed)


def _status(args, project_root):
    """fresheyes status <target> | --stats."""
    if args.stats:
        return controller.stats(project_root), constants.EXIT_DONE
    if not args.target:
        raise ValueError('status needs a target or --stats')
    return controller.status(project_root, args.target)


def _check(args, project_root):
    """fresheyes check [--isolation]."""
    settings = settings_lib.load(project_root)
    if args.isolation:
        result = selfcheck.run_check(settings, project_root)
        return ({'check': 'isolation', **result},
                constants.EXIT_DONE if result['passed']
                else constants.EXIT_ERROR)
    result = check.run(settings, project_root)
    return result, (constants.EXIT_DONE if result['ok']
                    else constants.EXIT_ERROR)


def _learned(args, project_root):
    """fresheyes learned <id> --source PATH [--test PATH], or
    learned <id> --none --why TEXT."""
    settings = settings_lib.load(project_root)
    options = {key: getattr(args, key) for key in
               ('source', 'test', 'none', 'why')}
    return (learn.answer(project_root, args.target, options,
                         patterns=settings.get('secret_patterns')),
            constants.EXIT_DONE)


def _add_kind(args, project_root):
    """fresheyes add-kind --name N --paths GLOB... --check Q... [--level L]
    [--project]."""
    return add_kind.add(project_root, args.name, args.paths, args.checks,
                        args.level, args.project)


def _register(args, project_root):
    """fresheyes register <folder>."""
    del project_root  # a layer is the user's, for every project
    return register.register(args.folder), constants.EXIT_DONE


def _report(args, project_root):
    """fresheyes report [--days N]: writes the report now."""
    if args.days is not None and args.days < 1:
        raise ValueError('--days must be 1 or more')
    settings = settings_lib.load(project_root)
    return {'report': weekly.write(settings, args.days)}, constants.EXIT_DONE


_COMMANDS = {'review': _review, 'decide': _decide, 'recheck': _recheck,
             'status': _status,
             'check': _check, 'register': _register, 'report': _report,
             'learned': _learned, 'add-kind': _add_kind}


def main(argv, environ=None):
    """Runs one command; returns its exit code."""
    environ = os.environ if environ is None else environ
    try:
        args = _parser().parse_args(argv)
        project_root = project.root(environ)
        data, code = _COMMANDS[args.command](args, project_root)
    except ValueError as error:
        _print({'error': str(error)})
        return constants.EXIT_ERROR
    _print(data)
    return code
