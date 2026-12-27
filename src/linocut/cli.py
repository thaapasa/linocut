"""The command line of linocut."""

import argparse
import sys
from importlib.metadata import version

from linocut.errors import LinocutError


class Parser(argparse.ArgumentParser):
    """Shows usage errors on one line, without the usage text."""

    def error(self, message):
        self.exit(2, f"{self.prog}: error: {message}\n")


def build_parser():
    parser = Parser(prog="linocut", description="Turns images into clean, layered SVGs.")
    parser.add_argument("--version", action="version", version=f"linocut {version('linocut')}")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if "command" not in args:
        parser.print_help()
        return 0
    try:
        args.command(args)
    except LinocutError as e:
        print(f"linocut: error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        message = f"{e.filename}: {e.strerror}" if e.filename else str(e)
        print(f"linocut: error: {message}", file=sys.stderr)
        return 1
    return 0


def run():
    sys.exit(main())
