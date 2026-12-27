"""Lists the paths of an SVG, or shows one of them."""

import re

from linocut.colors import BLUE
from linocut.files import read_text
from linocut.images import render_svg, write_png
from linocut.svg import PATH_TAG, attribute, path_fill, recolor_paths, svg_size

NUMBER = r"([-+]?(?:\d+\.?\d*|\.\d+))"
START = re.compile(rf"\s*[Mm]\s*{NUMBER}[\s,]*{NUMBER}")


def list_paths(src):
    for i, tag in enumerate(PATH_TAG.findall(read_text(src))):
        d = attribute(tag, "d") or ""
        start = START.match(d)
        at = f"starts at {float(start.group(1)):.0f},{float(start.group(2)):.0f}" if start else ""
        print(f"{i:4}  {path_fill(tag):9}  {len(d):6} chars  {at}".rstrip())


def show_path(src, number, out):
    """Renders the SVG at twice its size, with one path in magenta."""
    text = read_text(src)
    w, _ = svg_size(text, src)
    shown = recolor_paths(text, {number: "#ff00ff"}, src)
    write_png(out, render_svg(shown, src, max(1, round(w * 2)), BLUE))
    print(out)
