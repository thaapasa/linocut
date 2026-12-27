"""Writes a starting config for a redraw from the main colors of an image."""

import json
import os

import cv2
import numpy as np

from linocut.colors import bgr_hex
from linocut.errors import LinocutError
from linocut.files import same_file, write_text
from linocut.redraw import load_source

# Larger images are sampled, so that grouping their pixels doesn't take long.
SAMPLE = 200_000


def main_colors(px, count):
    """Groups BGR pixels by color. Returns the colors with their shares: the
    darkest one first, and the others from the largest share down. An image
    with fewer colors than the count gives fewer colors."""
    if len(px) > SAMPLE:
        px = px[np.random.default_rng(0).choice(len(px), SAMPLE, replace=False)]
    lab = cv2.cvtColor(px[None], cv2.COLOR_BGR2LAB)[0].astype(np.float32)
    # More groups than colors would split a color into groups that look the same.
    count = min(count, len(np.unique(lab, axis=0)))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.5)
    cv2.setRNGSeed(0)
    _, labels, centers = cv2.kmeans(lab, count, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    shares = np.bincount(labels.ravel(), minlength=count) / len(labels)
    bgr = cv2.cvtColor(np.clip(centers, 0, 255).astype(np.uint8)[None], cv2.COLOR_LAB2BGR)[0]
    darkest = int(centers[:, 0].argmin())
    colors = {bgr_hex(bgr[darkest]): 0.0}
    for color, share in zip(bgr, shares, strict=True):
        colors[bgr_hex(color)] = colors.get(bgr_hex(color), 0) + share
    outline, *rest = colors.items()
    return [outline, *sorted(rest, key=lambda item: -item[1])]


def init(src, config, count=6, force=False):
    if os.path.exists(config) and not force:
        raise LinocutError(f"{config} exists. To write over it, use --force")
    img, _, _ = load_source(src, 1)
    px = img[img[:, :, 3] > 250][:, :3]
    if len(px) == 0:
        raise LinocutError(f"{src} has no opaque pixels")
    colors = main_colors(px, count)
    names = ["outline"] + [f"fill{i}" for i in range(1, len(colors))]
    stem = os.path.splitext(config)[0]
    out = stem + ".svg"
    if same_file(out, src):
        out = stem + "-redrawn.svg"
    layers = [{"name": name, "color": color} for name, (color, _) in zip(names, colors, strict=True)]
    write_text(config, json.dumps({"src": src, "out": out, "layers": layers}, indent=2) + "\n")
    print(f"{config}: outline, then the fills from the largest down")
    for color, share in colors:
        print(f"  {color} {share * 100:5.1f} %")
