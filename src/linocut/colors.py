"""Conversions between hex colors and the BGR and Lab colors of OpenCV."""

import re

import cv2
import numpy as np

from linocut.errors import LinocutError

# The background of images for checking a result. It shows holes and stray edges.
BLUE = "#50a0dc"


def parse_color(text):
    """Returns the color as #rrggbb. The input can lack the #."""
    if not isinstance(text, str) or not re.fullmatch(r"#?[0-9a-fA-F]{6}", text):
        raise LinocutError(f"{text!r} is not a color such as #f8b866")
    return "#" + text.removeprefix("#")


def hex_bgr(color):
    return [int(color[5:7], 16), int(color[3:5], 16), int(color[1:3], 16)]


def bgr_hex(bgr):
    return f"#{int(bgr[2]):02x}{int(bgr[1]):02x}{int(bgr[0]):02x}"


def to_lab(colors):
    """Converts an array of BGR colors, one color on each row."""
    return cv2.cvtColor(np.asarray(colors, np.uint8)[None], cv2.COLOR_BGR2LAB)[0].astype(np.float32)
