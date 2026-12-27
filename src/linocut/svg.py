"""Reading and recoloring SVGs as text.

The SVGs that tracers write are flat lists of paths, so regular expressions are
enough, and everything else in the file stays as it was.
"""

import re

from linocut.errors import LinocutError

PATH_TAG = re.compile(r"<path\b[^>]*>")
QUOTED = r"""(?:"([^"]*)"|'([^']*)')"""


def is_svg(path):
    return path.lower().endswith(".svg")


def attribute(tag, name):
    m = re.search(rf"\s{name}\s*=\s*{QUOTED}", tag)
    if not m:
        return None
    return m.group(1) if m.group(1) is not None else m.group(2)


def svg_size(text, name):
    """Returns the width and the height of the frame. The name is for errors."""
    m = re.search(r"<svg\b[^>]*>", text)
    if not m:
        raise LinocutError(f"{name} is not an SVG")
    view_box = attribute(m.group(0), "viewBox")
    if view_box is not None:
        size = re.split(r"[\s,]+", view_box.strip())[2:]
    else:
        # VTracer writes no viewBox.
        size = [(attribute(m.group(0), key) or "").removesuffix("px") for key in ("width", "height")]
    try:
        w, h = (float(v) for v in size)
    except ValueError:
        w = h = 0
    if not (0 < w < float("inf") and 0 < h < float("inf")):
        raise LinocutError(f"{name} needs a viewBox, or a width and a height in pixels")
    return w, h


def path_fill(tag):
    fill = attribute(tag, "fill")
    if fill is None:
        m = re.search(r"fill:\s*([^;\"']+)", tag)
        fill = m.group(1) if m else "#000000"
    return fill.strip()


def set_fill(tag, color):
    tag = re.sub(rf"\sfill\s*=\s*{QUOTED}", "", tag)
    tag = re.sub(r"fill:\s*[^;\"']+;?", "", tag)
    return tag.replace("<path", f'<path fill="{color}"', 1)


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
