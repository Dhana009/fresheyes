"""Runs the front door: python3 -m fresheyes <command> (spec.md)."""

import sys

from fresheyes import cli

if __name__ == '__main__':
    sys.exit(cli.main(sys.argv[1:]))
