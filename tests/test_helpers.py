import json
import os
import re

import cv2
import numpy as np
import pytest
from conftest import HAIR, OUTLINE, SKIN, assert_color, bgra, draw_face, needs_svgo

SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 20">
<path id="left" class="c-a" fill="{SKIN}" d="M0 0L20 0L20 20L0 20Z"/>
<path style="fill:{HAIR}" d="M20.4.5h20v20h-20z"/>
<path d="m30-5 5 5z"/>
</svg>
"""


def write(path, text=SVG):
    with open(path, "w") as f:
        f.write(text)


def read(path):
    with open(path) as f:
        return f.read()


def test_init_lists_the_colors_by_area(cli):
    draw_face()
    code, out, err = cli("init", "face.png", "work/face.json", "--colors", 3)
    assert (code, err) == (0, "")
    config = json.loads(read("work/face.json"))
    assert (config["src"], config["out"]) == ("face.png", "work/face.svg")
    assert [layer["name"] for layer in config["layers"]] == ["outline", "fill1", "fill2"]
    for layer, color in zip(config["layers"], [OUTLINE, SKIN, HAIR], strict=True):
        assert_color(bgra(layer["color"]), color)
    assert out.count("%") == 3


def test_init_config_can_be_redrawn(cli):
    draw_face()
    cli("init", "face.png", "face.json")
    assert cli("redraw", "face.json")[0] == 0
    assert os.path.exists("face.svg")


def test_init_does_not_point_the_output_at_the_source(cli):
    write("art.svg")
    assert cli("init", "art.svg", "art.json", "--colors", 2)[0] == 0
    assert json.loads(read("art.json"))["out"] == "art-redrawn.svg"


def test_init_keeps_an_existing_config(cli, cli_error):
    draw_face()
    write("face.json", "mine")
    assert "face.json exists. To write over it, use --force" in cli_error("init", "face.png", "face.json")
    assert read("face.json") == "mine"
    assert cli("init", "face.png", "face.json", "--force")[0] == 0
    assert "layers" in read("face.json")


def test_init_writes_each_color_once(cli):
    draw_face(hair=False)
    _, out, _ = cli("init", "face.png", "face.json")
    assert len(json.loads(read("face.json"))["layers"]) == 2
    assert sum(float(share) for share in re.findall(r"([\d.]+) %", out)) == pytest.approx(100, abs=0.2)


@pytest.mark.parametrize(
    ("command", "ending"),
    [
        (("init", "a.png", "kept.svg"), ".json"),
        (("init", "a.png", "kept.svg", "--force"), ".json"),
        (("trace", "a.png", "a.png"), ".svg"),
        (("paths", "kept.svg", "--show", 1, "kept.svg"), ".png"),
        (("compare", "a.png", "a.png", "kept.svg"), ".png"),
    ],
)
def test_output_has_the_right_extension(cli_error, command, ending):
    draw_face("a.png")
    write("kept.svg")
    assert f"doesn't end in {ending}" in cli_error(*command)
    assert read("kept.svg") == SVG


def test_init_errors(cli_error):
    assert "face.png: No such file" in cli_error("init", "face.png", "face.json")
    draw_face()
    assert "'0' is not a whole number at least 1" in cli_error("init", "face.png", "a.json", "--colors", 0)
    cv2.imwrite("empty.png", np.zeros((5, 5, 4), np.uint8))
    assert "empty.png has no opaque pixels" in cli_error("init", "empty.png", "a.json")
    assert not os.path.exists("a.json")


def test_paths(cli):
    write("art.svg")
    code, out, _ = cli("paths", "art.svg")
    assert code == 0
    assert out.splitlines() == [
        f"   0  {SKIN}        21 chars  starts at 0,0",
        f"   1  {HAIR}        18 chars  starts at 20,0",
        "   2  #000000        10 chars  starts at 30,-5",
    ]


def test_paths_show_beats_css_classes(cli):
    write("art.svg", SVG.replace("<path id", "<style>.c-a{fill:red}</style><path id"))
    cli("paths", "art.svg", "--show", 0, "show.png")
    assert tuple(cv2.imread("show.png")[20, 20]) == (255, 0, 255)


def test_paths_show(cli):
    write("art.svg")
    code, out, _ = cli("paths", "art.svg", "--show", 1, "new/show.png")
    assert (code, out) == (0, "new/show.png\n")
    img = cv2.imread("new/show.png")
    assert img.shape == (40, 80, 3)
    assert tuple(img[20, 60]) == (255, 0, 255)
    assert_color([*img[20, 20], 255], SKIN)


def test_paths_errors(cli_error):
    assert "art.svg: No such file" in cli_error("paths", "art.svg")
    write("art.svg")
    assert "art.svg has no path 3" in cli_error("paths", "art.svg", "--show", 3, "a.png")
    assert "'x' is not a whole number" in cli_error("paths", "art.svg", "--show", "x", "a.png")


@needs_svgo
def test_minify(cli):
    square = '<path fill="#ff0000" d="M{} 0 L{} 0 L{} 10 Z"/>'
    text = SVG.replace("</svg>", square.format(0, 5, 5) + square.format(20, 25, 25) + "</svg>")
    write("a.svg", text)
    write("b.svg", text)
    code, out, _ = cli("minify", "a.svg", "b.svg")
    assert code == 0
    assert out.splitlines()[0] == f"a.svg: {len(text)} -> {os.path.getsize('a.svg')} bytes"
    assert len(read("a.svg")) < len(text)
    assert read("a.svg") == read("b.svg")
    assert read("a.svg").count("<path") == 5
    assert 'id="left"' in read("a.svg")


@needs_svgo
def test_minify_errors(cli_error):
    write("good.svg")
    assert "gone.svg: No such file" in cli_error("minify", "good.svg", "gone.svg")
    assert read("good.svg") == SVG
    broken = SVG.replace("</svg>", "<g")
    write("bad.svg", broken)
    assert "svgo can't minify bad.svg" in cli_error("minify", "bad.svg")
    assert read("bad.svg") == broken
    os.mkdir("folder")
    assert "folder: Is a directory" in cli_error("minify", "folder")


def test_minify_needs_svgo(cli_error, no_svgo):
    write("a.svg")
    assert "npm install -g svgo" in cli_error("minify", "a.svg")
    assert read("a.svg") == SVG


def test_compare(cli):
    draw_face("a.png")
    write("b.svg")
    code, out, _ = cli("compare", "a.png", "b.svg", "new/cmp.png", "--width", 200)
    assert (code, out) == (0, "new/cmp.png\n")
    img = cv2.imread("new/cmp.png")
    assert img.shape == (160, 410, 3)
    assert_color([*img[2, 2], 255], "#50a0dc")
    assert_color([*img[80, 100], 255], SKIN)
    assert tuple(img[80, 205]) == (255, 255, 255)
    assert_color([*img[50, 250], 255], SKIN)
    assert tuple(img[150, 250]) == (255, 255, 255)


def test_compare_crop_is_in_the_units_of_a(cli):
    draw_face("a.png")
    cli("compare", "a.png", "a.png", "cmp.png", "--width", 400, "--crop", "14,14,34,29.9")
    img = cv2.imread("cmp.png")
    assert img.shape == (63, 170, 3)
    assert_color([*img[30, 40], 255], HAIR)
    assert_color([*img[30, 130], 255], HAIR)


@pytest.mark.parametrize(
    ("crop", "message"),
    [
        ("1,2,3", "'1,2,3' is not four numbers"),
        ("1,2,3,x", "'1,2,3,x' is not four numbers"),
        ("0,-1,3,4", "'0,-1,3,4' is not four numbers"),
        ("30,0,10,10", "'30,0,10,10' is empty"),
        ("500,0,600,10", "The crop is outside a.png"),
    ],
)
def test_bad_crop(cli_error, crop, message):
    draw_face("a.png")
    assert message in cli_error("compare", "a.png", "a.png", "cmp.png", "--crop", crop)
    assert not os.path.exists("cmp.png")


def test_compare_errors(cli_error):
    draw_face("a.png")
    assert "b.png: No such file" in cli_error("compare", "a.png", "b.png", "cmp.png")
    assert "'0' is not a whole number" in cli_error("compare", "a.png", "a.png", "cmp.png", "--width", 0)
