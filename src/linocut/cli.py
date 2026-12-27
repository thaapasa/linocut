"""The command line of linocut."""

import argparse
import sys
from importlib.metadata import version

from linocut.config import REFERENCE, read_config
from linocut.errors import LinocutError
from linocut.redraw import redraw


class Parser(argparse.ArgumentParser):
    """Shows usage errors on one line, without the usage text."""

    def error(self, message):
        self.exit(2, f"{self.prog}: error: {message}\n")


def run_redraw(args):
    redraw(read_config(args.config), args.debug)


def add_redraw(commands):
    parser = commands.add_parser(
        "redraw",
        help="redraw an image as an SVG with one path per color",
        description="Redraws an image or a traced SVG as a clean SVG, as a config says. The SVG has one\n"
        "silhouette in the outline color, and one path per fill color on top of it.\n"
        "To write a starting config, use linocut init.",
        epilog=REFERENCE,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("config", metavar="config.json")
    parser.add_argument(
        "--debug",
        action="store_true",
        help="also write <out>.labels.png, which shows the layer of every pixel",
    )
    parser.set_defaults(command=run_redraw)


def build_parser():
    parser = Parser(prog="linocut", description="Turns images into clean, layered SVGs.")
    parser.add_argument("--version", action="version", version=f"linocut {version('linocut')}")
    commands = parser.add_subparsers(title="commands", metavar="<command>")
    add_redraw(commands)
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
