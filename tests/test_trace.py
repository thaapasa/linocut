import os
import re

import cv2
import numpy as np
import pytest
from conftest import HAIR, OUTLINE, SKIN, assert_color, bgra, draw_face, needs_svgo, render, write_config


def read(path):
    with open(path) as f:
        return f.read()


def fills(svg):
    return set(re.findall(r'fill="(#\w+)"', read(svg)))


@needs_svgo
def test_trace(cli):
    draw_face()
    code, out, err = cli("trace", "face.png", "new/face.svg")
    assert (code, err) == (0, "")
    assert out == f"new/face.svg ({os.path.getsize('new/face.svg')} bytes)\n"
    img = render("new/face.svg")
    assert_color(img[22, 50], HAIR)
    assert_color(img[40, 50], SKIN)
    assert_color(img[50, 50], OUTLINE)
    assert "<?xml" not in read("new/face.svg"), "SVGO ran"


def draw_blob(path="blob.png"):
    img = np.zeros((200, 200, 4), np.uint8)
    cv2.ellipse(img, (100, 100), (80, 50), 20, 0, 360, bgra(SKIN), -1)
    cv2.circle(img, (110, 90), 23, bgra(HAIR), -1)
    cv2.imwrite(path, img)


def decimals(svg):
    """The highest number of decimals in the path coordinates."""
    d = "".join(re.findall(r' d="([^"]*)"', read(svg)))
    return max(len(x) for x in re.findall(r"\.(\d+)", d) + [""])


def test_coordinates_have_one_decimal(cli, no_svgo):
    draw_blob()
    cli("trace", "blob.png", "blob.svg")
    assert decimals("blob.svg") == 1


@needs_svgo
def test_minifying_keeps_the_decimal(cli):
    draw_blob()
    cli("trace", "blob.png", "blob.svg")
    assert decimals("blob.svg") == 1


def test_trace_jpeg(cli):
    cv2.imwrite("a.jpg", np.full((40, 40, 3), bgra(SKIN)[:3], np.uint8))
    assert cli("trace", "a.jpg", "a.svg")[0] == 0
    assert_color(render("a.svg", 40)[20, 20], SKIN)


def test_palette_sets_the_colors(cli, no_svgo):
    draw_face()
    assert cli("trace", "face.png", "face.svg", "--palette", "#ff0000, 0000ff")[0] == 0
    assert fills("face.svg") <= {"#FF0000", "#0000FF"}
    assert_color(render("face.svg")[40, 50], "#ff0000")


def test_max_colors(cli, no_svgo):
    draw_face()
    cli("trace", "face.png", "face.svg", "--max-colors", 2)
    assert len(fills("face.svg")) <= 2


def test_speckle(cli, no_svgo):
    img = np.full((60, 60, 4), bgra(SKIN), np.uint8)
    img[30:35, 30:35] = bgra(HAIR)
    cv2.imwrite("dot.png", img)
    cli("trace", "dot.png", "big.svg")
    cli("trace", "dot.png", "small.svg", "--speckle", 2)
    assert (len(fills("big.svg")), len(fills("small.svg"))) == (1, 2)


def test_simplify(cli, no_svgo):
    draw_blob()
    cli("trace", "blob.png", "a.svg", "--simplify", 0)
    cli("trace", "blob.png", "b.svg", "--simplify", 5)
    assert os.path.getsize("a.svg") > os.path.getsize("b.svg")


def test_without_svgo(cli, no_svgo):
    draw_face()
    code, _, err = cli("trace", "face.png", "face.svg")
    assert code == 0
    assert "face.svg is not minified" in err and "npm install -g svgo" in err
    assert_color(render("face.svg")[40, 50], SKIN)


def test_trace_can_be_redrawn(cli):
    draw_face()
    cli("trace", "face.png", "traced.svg")
    assert cli("redraw", write_config(src="traced.svg"))[0] == 0
    assert_color(render("face.svg")[40, 50], SKIN)


@pytest.mark.parametrize(
    ("option", "message"),
    [
        (("--palette", "#ff0000,red"), "'red' is not a color"),
        (("--max-colors", "0"), "'0' is not a whole number at least 1"),
        (("--max-colors", "many"), "'many' is not a whole number"),
        (("--speckle", "200"), "'200' is not a whole number from 0 to 128"),
        (("--simplify", "nan"), "'nan' is not a number at least 0"),
    ],
)
def test_bad_options(cli_error, option, message):
    assert message in cli_error("trace", "face.png", "face.svg", *option)


def test_bad_source(cli_error):
    assert "face.png: No such file" in cli_error("trace", "face.png", "face.svg")
    with open("face.png", "w") as f:
        f.write("not an image")
    assert "Can't read face.png" in cli_error("trace", "face.png", "face.svg")
    cv2.imwrite("face.png", np.zeros((20, 20, 4), np.uint8))
    assert "face.png is fully transparent" in cli_error("trace", "face.png", "face.svg")
    assert not os.path.exists("face.svg")
