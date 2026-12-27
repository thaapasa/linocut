"""Reading, rendering and writing images as arrays of pixels."""

import os

import cv2
import numpy as np
import resvg_py

from linocut.errors import LinocutError
from linocut.files import read_bytes, write_bytes
from linocut.svg import set_frame, view_box


def decode(data):
    if not data:
        return None
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)


def read_image(path):
    """Reads a raster image as BGRA, 8 bits per channel."""
    img = decode(read_bytes(path))
    if img is not None and img.dtype == np.uint16:
        img = (img >> 8).astype(np.uint8)
    if img is None or img.dtype != np.uint8:
        raise LinocutError(f"Can't read {path} as an image")
    if img.ndim == 2:
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGRA)
    if img.shape[2] == 3:
        return cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    return img


def render_svg(text, path, scale, background=None):
    """Renders the text of an SVG as BGRA, at the given number of pixels per
    unit. The path is for errors, and for finding the images that the SVG links
    to."""
    # The image has whole pixels, so its frame can differ from the frame of the
    # SVG by a part of a pixel. The viewBox takes up the difference, because
    # fitting the drawing to the image would change its scale. resvg_py can
    # scale too, but it stretches a drawing with a fractional size.
    x, y, w, h = view_box(text, path)
    width, height = max(1, round(w * scale)), max(1, round(h * scale))
    text = set_frame(text, (x, y, width / scale, height / scale), width, height)
    try:
        png = resvg_py.svg_to_bytes(
            svg_string=text,
            background=background,
            dpi=96,
            resources_dir=os.path.dirname(os.path.abspath(path)),
        )
    except ValueError as e:
        raise LinocutError(f"Can't render {path}: {e}") from None
    return decode(png)


def write_png(path, img):
    write_bytes(path, cv2.imencode(".png", img)[1].tobytes())
