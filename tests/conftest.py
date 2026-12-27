"""Small images drawn in code, and helpers for the tests."""

import json
import re
import shutil

import cv2
import numpy as np
import pytest

from linocut.cli import main

OUTLINE = "#2a1202"
SKIN = "#fbc688"
HAIR = "#6e3a16"
SHIRT = "#2060d0"

needs_svgo = pytest.mark.skipif(not shutil.which("svgo"), reason="svgo is not on PATH")


@pytest.fixture(autouse=True)
def work_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def no_svgo(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path_factory.mktemp("empty-path")))


@pytest.fixture
def fake_svgo(tmp_path_factory, monkeypatch):
    """Puts a shell script on PATH as svgo."""
    folder = tmp_path_factory.mktemp("bin")
    monkeypatch.setenv("PATH", str(folder))

    def write(script, shebang="#!/bin/sh"):
        svgo = folder / "svgo"
        svgo.write_text(f"{shebang}\n{script}\n")
        svgo.chmod(0o755)

    return write


@pytest.fixture
def cli(capsys):
    """Runs a command. Returns its exit code, stdout and stderr."""

    def run(*args):
        try:
            code = main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
        out, err = capsys.readouterr()
        return code, out, err

    return run


@pytest.fixture
def cli_error(cli):
    """Runs a command that must fail. Returns its error message."""

    def run(*args):
        code, _, err = cli(*args)
        assert code != 0
        assert err.count("\n") == 1, f"not one line: {err}"
        assert "error: " in err
        return err

    return run


def bgra(color):
    return (int(color[5:7], 16), int(color[3:5], 16), int(color[1:3], 16), 255)


def draw_face(path="face.png", hair=True, mouth=True):
    """A face of 100 x 80 pixels: an outline, skin, hair and a mouth line."""
    img = np.zeros((80, 100, 4), np.uint8)
    cv2.rectangle(img, (10, 10), (89, 69), bgra(OUTLINE), -1)
    cv2.rectangle(img, (14, 14), (85, 65), bgra(SKIN), -1)
    if hair:
        cv2.rectangle(img, (14, 14), (85, 29), bgra(HAIR), -1)
    if mouth:
        cv2.rectangle(img, (35, 48), (64, 51), bgra(OUTLINE), -1)
    cv2.imwrite(path, img)
    return path


FACE_LAYERS = [
    {"name": "outline", "color": OUTLINE},
    {"name": "skin", "color": SKIN},
    {"name": "hair", "color": HAIR},
]


def write_config(path="face.json", **settings):
    config = {"src": "face.png", "out": "face.svg", "layers": FACE_LAYERS, "minify": False, **settings}
    config = {k: v for k, v in config.items() if v is not ...}
    with open(path, "w") as f:
        json.dump(config, f)
    return path


def paths(svg):
    """The class, fill and d of each path of an SVG file."""
    with open(svg) as f:
        tags = re.findall(r"<path[^>]*>", f.read())
    return [tuple(re.search(rf'\s{k}="([^"]*)"', t).group(1) for k in ("class", "fill", "d")) for t in tags]


def bounds(d):
    """The box around all the points of a path with absolute coordinates."""
    points = np.array(re.findall(r"-?[\d.]+", d), float).reshape(-1, 2)
    return points.min(0), points.max(0)


def render(svg, width=100):
    from linocut.images import render_svg
    from linocut.svg import svg_size

    with open(svg) as f:
        text = f.read()
    return render_svg(text, svg, width / svg_size(text, svg)[0])


def assert_color(pixel, color):
    assert np.abs(np.asarray(pixel, int) - bgra(color)).max() <= 3, f"{pixel} is not {color}"
