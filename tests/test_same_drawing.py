"""Checks that a config keeps giving the same drawing, and that each setting has
an effect. The sizes have a tolerance, because a new version of OpenCV or resvg
can move an edge by a fraction of a pixel."""

import cv2
import numpy as np
import pytest
from conftest import HAIR, OUTLINE, SHIRT, SKIN, bgra, bounds, paths, write_config

from linocut.images import render_svg

LAYERS = [
    {"name": "outline", "color": OUTLINE},
    {"name": "skin", "color": SKIN},
    {"name": "hair", "color": HAIR},
    {"name": "shirt", "color": SHIRT},
]


def draw_scene(path="scene.png"):
    """Shapes that together react to every setting."""
    img = np.zeros((110, 140, 4), np.uint8)
    outline, skin, hair, shirt = (bgra(layer["color"]) for layer in LAYERS)
    cv2.ellipse(img, (70, 55), (62, 48), 0, 0, 360, outline, -1)
    cv2.ellipse(img, (70, 55), (57, 43), 0, 0, 360, skin, -1)
    # It runs off the top and the bottom of the frame.
    cv2.rectangle(img, (56, 0), (84, 109), outline, -1)
    cv2.rectangle(img, (60, 0), (80, 109), hair, -1)
    # A star has sharp corners, and a ring has a hole with another fill in it.
    star = [
        [100, 28],
        [104, 40],
        [116, 40],
        [106, 47],
        [110, 59],
        [100, 51],
        [90, 59],
        [94, 47],
        [85, 40],
        [96, 40],
    ]
    cv2.fillPoly(img, [np.array(star)], shirt)
    cv2.circle(img, (36, 40), 11, hair, -1)
    cv2.circle(img, (36, 40), 6, shirt, -1)
    # Lines: a normal one, a tiny one, a seam, and one that ends in the outline.
    cv2.line(img, (22, 66), (48, 72), outline, 3)
    cv2.line(img, (96, 66), (98, 66), outline, 3)
    cv2.line(img, (92, 74), (112, 70), outline, 1)
    cv2.line(img, (30, 82), (60, 80), outline, 3)
    # Specks: one that is a patch, and one that is big enough to stay.
    cv2.rectangle(img, (88, 82), (91, 85), hair, -1)
    cv2.rectangle(img, (98, 80), (105, 87), hair, -1)
    cv2.imwrite(path, img)


def redraw(cli, **settings):
    settings = {"src": "scene.png", "out": "scene.svg", "layers": LAYERS, "lines": {}, **settings}
    code, _, err = cli("redraw", write_config(**settings))
    assert (code, err) == (0, "")
    return paths("scene.svg")


def measure(found):
    """The class, the number of shapes, the box and the area of each path."""
    result = []
    for name, _, d in found:
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-40 -40 220 190"><path d="{d}"/></svg>'
        area = render_svg(svg, "path.svg", 880)[:, :, 3].sum() / 255 / 16
        low, high = bounds(d)
        result.append((name, d.count("M"), [*low, *high], area))
    return result


ALL_SETTINGS = {
    "scale": 3,
    "smooth": 1,
    "minLine": 1,
    "edge": 2,
    "under": 5,
    "minArea": 10,
    "speckle": 30,
    "alphamax": 0.9,
    "opttolerance": 0.5,
    "openEdges": ["top", "bottom"],
    "pad": 8,
    "lines": {"maxWidth": 6, "minArea": 4, "minFill": 0.7, "overlap": 2},
}
EXPECTED = {
    "defaults": [
        ("c-outline", 1, [7.7, 0.0, 133.0, 110.0], 9913),
        ("c-skin", 2, [12.7, 12.5, 128.2, 98.5], 6064),
        ("c-hair", 4, [22.9, 0.0, 106.0, 110.0], 3259),
        ("c-shirt", 2, [30.0, 29.0, 117.8, 60.0], 474),
        ("c-outline", 1, [58.2, -0.1, 82.8, 2.4], 34),
        ("c-outline", 1, [27.2, 9.6, 62.5, 101.4], 499),
        ("c-outline", 1, [81.0, 9.6, 86.2, 101.4], 342),
        ("c-outline", 1, [20.2, 64.1, 50.8, 74.9], 129),
        ("c-outline", 1, [59.2, 107.6, 82.8, 110.1], 34),
    ],
    "all settings": [
        ("c-outline", 1, [7.8, -8.0, 133.2, 118.0], 10375),
        ("c-skin", 2, [11.5, 11.2, 128.0, 100.0], 6441),
        ("c-hair", 5, [23.1, -8.0, 106.0, 118.0], 3486),
        ("c-shirt", 2, [28.4, 27.4, 116.1, 59.0], 468),
        ("c-outline", 1, [58.2, -8.3, 82.8, -4.1], 52),
        ("c-outline", 1, [53.9, 9.7, 61.3, 79.2], 267),
        ("c-outline", 1, [81.0, 9.7, 87.1, 101.3], 351),
        ("c-outline", 1, [94.7, 63.8, 100.0, 68.7], 16),
        ("c-outline", 1, [20.7, 64.6, 50.0, 74.6], 122),
        ("c-outline", 1, [28.9, 76.7, 56.9, 85.1], 129),
        ("c-outline", 1, [53.8, 81.6, 61.3, 101.2], 76),
        ("c-outline", 1, [58.2, 114.1, 82.8, 118.3], 52),
    ],
}


@pytest.mark.parametrize("name", ["defaults", "all settings"])
def test_same_drawing(cli, name):
    draw_scene()
    found = measure(redraw(cli, **(ALL_SETTINGS if name == "all settings" else {})))
    assert [m[:2] for m in found] == [m[:2] for m in EXPECTED[name]]
    for (cls, _, box, area), (_, _, old_box, old_area) in zip(found, EXPECTED[name], strict=True):
        assert box == pytest.approx(old_box, abs=0.5), cls
        assert area == pytest.approx(old_area, rel=0.02, abs=1), cls


@pytest.mark.parametrize(
    "settings",
    [
        {"scale": 2},
        {"smooth": 2},
        {"minLine": 0.5},
        {"edge": 4},
        {"under": 1},
        {"minArea": 5},
        {"speckle": 1500},
        {"alphamax": 0.3},
        {"opttolerance": 0.1},
        {"openEdges": ["top"]},
        {"openEdges": ["bottom"]},
        {"lines": {"maxWidth": 2.5}},
        {"lines": {"minArea": 200}},
        {"lines": {"minFill": 1}},
        {"lines": {"overlap": 4}},
    ],
    ids=str,
)
def test_setting_changes_the_drawing(cli, settings):
    draw_scene()
    assert redraw(cli, **settings) != redraw(cli)


def test_pad_changes_the_drawing(cli):
    draw_scene()
    edges = ["top", "bottom"]
    assert redraw(cli, openEdges=edges, pad=5) != redraw(cli, openEdges=edges)
