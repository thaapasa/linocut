"""Shows two images side by side."""

import cv2
import numpy as np

from linocut.colors import BLUE, hex_bgr
from linocut.errors import LinocutError
from linocut.files import read_text
from linocut.images import read_image, render_svg, write_png
from linocut.svg import is_svg, svg_size


def load_on_blue(path, width):
    """Returns the BGR image at the given width, and its original width."""
    if is_svg(path):
        text = read_text(path)
        own_width, _ = svg_size(text, path)
        return render_svg(text, path, width / own_width, BLUE)[:, :, :3], own_width
    img = read_image(path)
    h, own_width = img.shape[:2]
    size = (width, max(1, round(h * width / own_width)))
    img = cv2.resize(img, size, interpolation=cv2.INTER_AREA).astype(np.float32)
    a = img[:, :, 3:] / 255
    return (img[:, :, :3] * a + np.array(hex_bgr(BLUE), np.float32) * (1 - a)).astype(np.uint8), own_width


def compare(a, b, out, width=800, crop=None):
    """The crop is x0, y0, x1, y1 in the units of a."""
    (img_a, own_width), (img_b, _) = load_on_blue(a, width), load_on_blue(b, width)
    imgs = [img_a, img_b]
    if crop:
        x0, y0, x1, y1 = (int(v * width / own_width) for v in crop)
        imgs = [img[y0:y1, x0:x1] for img in imgs]
        for path, img in zip([a, b], imgs, strict=True):
            if img.size == 0:
                raise LinocutError(f"The crop is outside {path}, or too small")
    h = max(img.shape[0] for img in imgs)
    white = (255, 255, 255)
    imgs = [cv2.copyMakeBorder(m, 0, h - m.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=white) for m in imgs]
    write_png(out, np.hstack([imgs[0], np.full((h, 10, 3), 255, np.uint8), imgs[1]]))
    print(out)
