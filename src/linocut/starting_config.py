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
    darkest one first, and the others from the largest share down."""
    if len(px) > SAMPLE:
        px = px[np.random.default_rng(0).choice(len(px), SAMPLE, replace=False)]
    lab = cv2.cvtColor(px[None], cv2.COLOR_BGR2LAB)[0].astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.5)
    cv2.setRNGSeed(0)
    _, labels, centers = cv2.kmeans(lab, count, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    shares = np.bincount(labels.ravel(), minlength=count) / len(labels)
    bgr = cv2.cvtColor(np.clip(centers, 0, 255).astype(np.uint8)[None], cv2.COLOR_LAB2BGR)[0]
    darkest = int(centers[:, 0].argmin())
    rest = sorted((i for i in range(count) if i != darkest), key=lambda i: -shares[i])
    return [(bgr_hex(bgr[i]), shares[i]) for i in [darkest, *rest]]


def init(src, config, count=6):
    img, _, _ = load_source(src, 1)
    px = img[img[:, :, 3] > 250][:, :3]
    if len(px) < count:
        raise LinocutError(f"{src} has {len(px)} opaque pixels, too few for {count} colors")
    colors = main_colors(px, count)
    names = ["outline"] + [f"fill{i}" for i in range(1, count)]
    stem = os.path.splitext(config)[0]
    out = stem + ".svg"
    if same_file(out, src):
        out = stem + "-redrawn.svg"
    layers = [{"name": name, "color": color} for name, (color, _) in zip(names, colors, strict=True)]
    write_text(config, json.dumps({"src": src, "out": out, "layers": layers}, indent=2) + "\n")
    print(f"{config}: outline, then the fills from the largest down")
    for color, share in colors:
        print(f"  {color} {share * 100:5.1f} %")
