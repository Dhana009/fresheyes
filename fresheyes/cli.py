"""The front door: fresheyes <command> prints one JSON object (spec.md).

Exit codes: 0 passed or nothing to do; 1 the author has work (fixing,
incomplete); 3 with the person (waiting_for_person, closed_unresolved);
2 an error.
"""

import argparse
import json
import sys

from fresheyes import constants
from fresheyes import project
from fresheyes import selfcheck
from fresheyes import settings as settings_lib


class _Parser(argparse.ArgumentParser):
    """An argument parser that raises instead of printing and exiting."""

    def error(self, message):
        raise ValueError(message)


def _parser():
    """Returns the command line's parser."""
    parser = _Parser(prog='fresheyes', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('check', add_help=False)
    check.add_argument('--isolation', action='store_true')
    return parser


def _print(data):
    """Prints one JSON object."""
    sys.stdout.write(json.dumps(data, ensure_ascii=False) + '\n')


def _check(args, settings, project_root):
    """fresheyes check [--isolation]."""
    if args.isolation:
        result = selfcheck.run_check(settings, project_root)
        _print({'check': 'isolation', **result})
        return constants.EXIT_DONE if result['passed'] else constants.EXIT_ERROR
    _print({'error': 'check of kinds is not built yet'})
    return constants.EXIT_ERROR


_COMMANDS = {'check': _check}


def main(argv):
    """Runs one command; returns its exit code."""
    try:
        args = _parser().parse_args(argv)
        project_root = project.root()
        settings = settings_lib.load(project_root)
        return _COMMANDS[args.command](args, settings, project_root)
    except ValueError as error:
        _print({'error': str(error)})
        return constants.EXIT_ERROR
