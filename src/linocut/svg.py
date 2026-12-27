"""Reading and recoloring SVGs as text.

The SVGs that tracers write are flat lists of paths, so regular expressions are
enough, and everything else in the file stays as it was.
"""

import re

from linocut.errors import LinocutError

ROOT_TAG = re.compile(r"<svg\b[^>]*>")
PATH_TAG = re.compile(r"<path\b[^>]*>")
QUOTED = r"""(?:"([^"]*)"|'([^']*)')"""
STYLE_FILL = re.compile(r"(?:^|(?<=;))\s*fill\s*:([^;]*)")

# Pixels per unit, at the 96 pixels per inch of CSS.
UNITS = {"": 1, "px": 1, "pt": 96 / 72, "pc": 16, "in": 96, "cm": 96 / 2.54, "mm": 96 / 25.4}


def is_svg(path):
    return path.lower().endswith(".svg")


def attribute(tag, name):
    m = re.search(rf"\s{name}\s*=\s*{QUOTED}", tag)
    if not m:
        return None
    return m.group(1) if m.group(1) is not None else m.group(2)


def to_pixels(length):
    m = re.fullmatch(r"\s*([\d.]+(?:[eE][-+]?\d+)?)\s*([a-z]*)\s*", length or "")
    if not m or m.group(2) not in UNITS:
        raise ValueError(f"{length!r} is not an absolute length")
    return float(m.group(1)) * UNITS[m.group(2)]


def view_box(text, name):
    """Returns the left, the top, the width and the height of the frame. The
    name is for errors."""
    m = ROOT_TAG.search(text)
    if not m:
        raise LinocutError(f"{name} is not an SVG")
    box = attribute(m.group(0), "viewBox")
    try:
        if box is not None:
            x, y, w, h = (float(v) for v in re.split(r"[\s,]+", box.strip()))
        else:
            # VTracer writes no viewBox.
            x = y = 0
            w, h = (to_pixels(attribute(m.group(0), key)) for key in ("width", "height"))
    except ValueError:
        x = y = w = h = 0
    if not (0 < w < float("inf") and 0 < h < float("inf")):
        raise LinocutError(f"{name} needs a viewBox, or a width and a height in a unit such as px or mm")
    return x, y, w, h


def svg_size(text, name):
    """Returns the width and the height of the frame. The name is for errors."""
    return view_box(text, name)[2:]


def set_frame(text, box, width, height):
    """Sets the viewBox, the width and the height of the SVG."""

    def change(m):
        tag = m.group(0)
        for key in ("viewBox", "width", "height"):
            tag = re.sub(rf"\s{key}\s*=\s*{QUOTED}", "", tag)
        frame = f'viewBox="{" ".join(map(str, box))}" width="{width}" height="{height}"'
        return tag.replace("<svg", f"<svg {frame}", 1)

    return ROOT_TAG.sub(change, text, count=1)


def path_fill(tag):
    m = STYLE_FILL.search(attribute(tag, "style") or "")
    return (m.group(1) if m else attribute(tag, "fill") or "#000000").strip()


def set_fill(tag, color):
    """Sets the fill in the style of the path, because a rule for a CSS class
    beats the fill attribute."""
    style = STYLE_FILL.sub("", attribute(tag, "style") or "").strip("; ")
    style = f"fill:{color};{style}".rstrip(";")
    quote = "'" if '"' in style else '"'
    tag = re.sub(rf"\sstyle\s*=\s*{QUOTED}", "", tag)
    return tag.replace("<path", f"<path style={quote}{style}{quote}", 1)


def recolor_paths(text, colors, name):
    """Gives new fills to the paths of an SVG, by their numbers from 0 up."""
    count = len(PATH_TAG.findall(text))
    for number in colors:
        if not 0 <= number < count:
            raise LinocutError(f"{name} has no path {number}. It has {count} paths, numbered from 0")
    index = -1

    def change(m):
        nonlocal index
        index += 1
        return set_fill(m.group(0), colors[index]) if index in colors else m.group(0)

    return PATH_TAG.sub(change, text)
