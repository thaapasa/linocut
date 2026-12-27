"""The command line of linocut."""

import argparse
import math
import sys
from importlib.metadata import version

from linocut.colors import parse_color
from linocut.config import REFERENCE, read_config
from linocut.errors import LinocutError
from linocut.redraw import redraw
from linocut.trace import trace


class Parser(argparse.ArgumentParser):
    """Shows usage errors on one line, without the usage text."""

    def error(self, message):
        self.exit(2, f"{self.prog}: error: {message}\n")


def number(kind, low, high=math.inf):
    """An argument type for numbers from low to high."""

    def parse(text):
        try:
            value = kind(text)
        except ValueError:
            value = math.nan
        if not low <= value <= high or value == math.inf:
            limit = f"at least {low}" if high == math.inf else f"from {low} to {high}"
            word = "a whole number" if kind is int else "a number"
            raise argparse.ArgumentTypeError(f"{text!r} is not {word} {limit}")
        return value

    return parse


def palette(text):
    try:
        return [parse_color(color.strip()) for color in text.split(",")]
    except LinocutError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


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


def run_trace(args):
    trace(args.input, args.output, args.palette, args.max_colors, args.speckle, args.simplify)


def add_trace(commands):
    parser = commands.add_parser(
        "trace",
        help="trace an image as it is, such as a painted one",
        description="Traces an image to an SVG with VTracer.",
    )
    parser.add_argument("input", help="a raster image, such as a PNG or a JPEG")
    parser.add_argument("output", metavar="output.svg")
    parser.add_argument(
        "--palette",
        type=palette,
        metavar="COLORS",
        help="fixed colors, such as '#2a1a08,#f8b866,#e01010'. Use it when the automatic color "
        "reduction merges colors",
    )
    parser.add_argument(
        "--max-colors",
        type=number(int, 1),
        default=16,
        metavar="N",
        help="number of colors when no palette is given (default: %(default)s)",
    )
    parser.add_argument(
        "--speckle",
        type=number(int, 0, 128),
        default=8,
        metavar="PX",
        help="drop patches smaller than this, from 0 to 128 (default: %(default)s)",
    )
    parser.add_argument(
        "--simplify",
        type=number(float, 0),
        default=1.5,
        metavar="PX",
        help="curve tolerance (default: %(default)s)",
    )
    parser.set_defaults(command=run_trace)


def build_parser():
    parser = Parser(prog="linocut", description="Turns images into clean, layered SVGs.")
    parser.add_argument("--version", action="version", version=f"linocut {version('linocut')}")
    commands = parser.add_subparsers(title="commands", metavar="<command>")
    add_redraw(commands)
    add_trace(commands)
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
