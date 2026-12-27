"""Traces an image to an SVG with VTracer."""

import os

import vtracer

from linocut.errors import LinocutError
from linocut.files import read_bytes, write_text
from linocut.images import read_image
from linocut.minify import DEFAULT_PLUGINS, minify_output


def trace(src, out, palette=None, max_colors=16, speckle=8, simplify=1.5):
    config = vtracer.Config(
        mode="spline",
        optimize=2,
        path_precision=1,
        filter_speckle=speckle,
        simplify=simplify,
        palette=palette,
        max_colors=None if palette else max_colors,
    )
    # VTracer crashes on an image with nothing to trace.
    if not read_image(src)[:, :, 3].any():
        raise LinocutError(f"{src} is fully transparent")
    try:
        svg = vtracer.convert_bytes(read_bytes(src), config)
    except ValueError as e:
        raise LinocutError(f"Can't trace {src}: {e}") from None
    write_text(out, svg)
    minify_output(out, DEFAULT_PLUGINS)
    print(f"{out} ({os.path.getsize(out)} bytes)")
