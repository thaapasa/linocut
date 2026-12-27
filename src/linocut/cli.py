"""The command line of linocut."""

import argparse
import math
import os
import sys
from importlib.metadata import version

from linocut.colors import parse_color
from linocut.compare import compare
from linocut.config import REFERENCE, read_config
from linocut.errors import LinocutError
from linocut.minify import minify
from linocut.paths import list_paths, show_path
from linocut.redraw import redraw
from linocut.starting_config import init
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


def output(extension):
    """An argument type for a file to write. The extension is checked, because a
    wrong one is usually another file that the command would write over."""

    def parse(text):
        if not text.lower().endswith(extension):
            raise argparse.ArgumentTypeError(f"{text!r} doesn't end in {extension}")
        return text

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
    parser.add_argument("output", metavar="output.svg", type=output(".svg"))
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


def run_init(args):
    init(args.source, args.config, args.colors, args.force)


def add_init(commands):
    parser = commands.add_parser(
        "init",
        help="write a starting config for redraw",
        description="Finds the main colors of an image and writes a config for linocut redraw. The darkest "
        "color becomes the outline.",
    )
    parser.add_argument("source", help="a PNG with a transparent background, or an SVG")
    parser.add_argument("config", metavar="config.json", type=output(".json"))
    parser.add_argument(
        "--colors",
        type=number(int, 1),
        default=6,
        metavar="N",
        help="number of colors to find (default: %(default)s)",
    )
    parser.add_argument("--force", action="store_true", help="write over an existing config")
    parser.set_defaults(command=run_init)


def run_paths(args):
    if args.show is None:
        list_paths(args.source)
    else:
        show_path(args.source, *args.show)


class ShowPath(argparse.Action):
    """Checks the number of a path and the name of the image to write."""

    def __call__(self, parser, namespace, values, option_string=None):
        try:
            values = [number(int, 0)(values[0]), output(".png")(values[1])]
        except argparse.ArgumentTypeError as e:
            raise argparse.ArgumentError(self, str(e)) from None
        setattr(namespace, self.dest, values)


def add_paths(commands):
    parser = commands.add_parser(
        "paths",
        help="list the paths of an SVG, for recolor in a config",
        description="Lists the paths of an SVG with their fills, for recolor in a config.",
    )
    parser.add_argument("source", metavar="source.svg")
    parser.add_argument(
        "--show",
        nargs=2,
        action=ShowPath,
        metavar=("N", "out.png"),
        help="render the SVG at twice its size instead, with path N in magenta",
    )
    parser.set_defaults(command=run_paths)


def run_minify(args):
    minify(args.svg)


def add_minify(commands):
    parser = commands.add_parser(
        "minify",
        help="minify SVGs as a redraw does",
        description="Minifies SVGs in place with SVGO, as a redraw does. The paths and the ids stay.",
    )
    parser.add_argument("svg", nargs="+")
    parser.set_defaults(command=run_minify)


def run_compare(args):
    compare(args.a, args.b, args.output, args.width, args.crop)


def crop_box(text):
    try:
        x0, y0, x1, y1 = (number(float, 0)(value) for value in text.split(","))
    except (ValueError, argparse.ArgumentTypeError):
        raise argparse.ArgumentTypeError(f"{text!r} is not four numbers such as 150,150,300,300") from None
    if x0 >= x1 or y0 >= y1:
        raise argparse.ArgumentTypeError(f"{text!r} is empty. The order is X0,Y0,X1,Y1")
    return x0, y0, x1, y1


def add_compare(commands):
    parser = commands.add_parser(
        "compare",
        help="show two images side by side",
        description="Shows two images side by side on blue, such as a source and its redraw. Each one is an "
        "SVG or a raster image.",
    )
    parser.add_argument("a")
    parser.add_argument("b")
    parser.add_argument("output", metavar="out.png", type=output(".png"))
    parser.add_argument(
        "--width",
        type=number(int, 1),
        default=800,
        metavar="PX",
        help="width of each image (default: %(default)s)",
    )
    parser.add_argument(
        "--crop",
        type=crop_box,
        metavar="X0,Y0,X1,Y1",
        help="show only this area, in the units of a",
    )
    parser.set_defaults(command=run_compare)


def build_parser():
    parser = Parser(prog="linocut", description="Turns images into clean, layered SVGs.")
    parser.add_argument("--version", action="version", version=f"linocut {version('linocut')}")
    commands = parser.add_subparsers(title="commands", metavar="<command>")
    for add in (add_init, add_redraw, add_trace, add_paths, add_minify, add_compare):
        add(commands)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if "command" not in args:
        parser.print_help()
        return 0
    try:
        args.command(args)
        sys.stdout.flush()
    except LinocutError as e:
        print(f"linocut: error: {e}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        # The reader has closed the pipe, as head does. Python would show an
        # error when it flushes the rest of the output on exit.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    except OSError as e:
        message = f"{e.filename}: {e.strerror}" if e.filename else str(e)
        print(f"linocut: error: {message}", file=sys.stderr)
        return 1
    return 0


def run():
    sys.exit(main())
