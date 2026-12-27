import re

import pytest
from conftest import FACE_LAYERS, write_config

from linocut import config
from linocut.config import parse_config


def raw(**settings):
    return {"src": "a.png", "out": "a.svg", "layers": FACE_LAYERS, **settings}


def test_defaults():
    cfg = parse_config(raw())
    assert (cfg.scale, cfg.smooth, cfg.min_line, cfg.edge, cfg.under) == (4, 0.75, 1.5, 1.5, 3)
    assert (cfg.min_area, cfg.speckle, cfg.alphamax, cfg.opttolerance, cfg.pad) == (40, 20, 1.1, 1.5, 24)
    assert (cfg.minify, cfg.open_edges, cfg.recolor, cfg.lines) == (True, [], {}, None)
    lines = parse_config(raw(lines={})).lines
    assert (lines.max_width, lines.min_area, lines.min_fill, lines.overlap) == (8, 10, 0.85, 1)


def test_null_is_the_default():
    empty = dict.fromkeys(["scale", "openEdges", "minify", "recolor", "lines"])
    assert parse_config(raw(**empty)) == parse_config(raw())
    assert parse_config(raw(scale=2.0)).scale == 2


def test_reference_names_every_setting():
    with open(config.__file__) as f:
        code = f.read().split('"""\n', 2)[2]
    keys = re.findall(r'\.(?:number|texts|text|get|color)\(\s*"(\w+)"', code)
    assert len(keys) > 20
    for key in keys:
        assert re.search(rf"^ +{key} ", config.REFERENCE, re.MULTILINE), key


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"smoth": 1}, "there is no setting named smoth"),
        ({"layers": [{"name": "a", "color": "#ffffff", "edge": 0}]}, "no setting named layers[0].edge"),
        ({"lines": {"width": 3}}, "no setting named lines.width"),
        ({"src": None}, "src is missing"),
        ({"out": "face.json"}, "out must be a file that ends in .svg, not face.json"),
        ({"scale": 2.5}, "scale must be a whole number, not 2.5"),
        ({"src": ...}, "src is missing"),
        ({"out": ...}, "out is missing"),
        ({"layers": ...}, "layers is missing"),
        ({"layers": []}, "layers is empty"),
        ({"layers": {}}, "layers must be a list"),
        ({"layers": ["skin"]}, "layers[0] must be an object"),
        ({"layers": [{"color": "#ffffff"}]}, "layers[0].name is missing"),
        ({"layers": [{"name": "skin"}]}, "layers[0].color is missing"),
        ({"layers": [{"name": "Big Hat", "color": "#ffffff"}]}, "kebab case, such as shirt-logo: 'Big Hat'"),
        ({"layers": [{"name": "skin", "color": "#fff"}]}, "layers[0].color: '#fff' is not a color"),
        ({"layers": [{"name": "skin", "color": "#fffffg"}]}, "layers[0].color: '#fffffg' is not a color"),
        ({"layers": [{"name": "a", "color": "#ffffff", "also": ["red"]}]}, "layers[0].also: 'red'"),
        ({"layers": [{"name": "a", "color": "#ffffff", "also": "#ffffff"}]}, "layers[0].also must be a list"),
        ({"layers": [{"name": "a", "color": "#ffffff", "covers": ["b"]}]}, "no layer named 'b'"),
        ({"scale": 0}, "scale must be at least 1, not 0"),
        ({"scale": "4"}, "scale must be a number"),
        ({"scale": True}, "scale must be a number"),
        ({"smooth": 0}, "smooth must be greater than 0, not 0"),
        ({"minArea": float("nan")}, "minArea must be a number"),
        ({"openEdges": ["up"]}, "openEdges: 'up' is not one of"),
        ({"minify": "no"}, "minify must be true or false"),
        ({"recolor": {"x": "#ffffff"}}, "recolor: 'x' is not a path number"),
        ({"recolor": {"1": "x"}}, "recolor.1: 'x' is not a color"),
        ({"lines": True}, "lines must be an object"),
        ({"lines": {"minFill": 2}}, "lines.minFill must be at least 0 and at most 1, not 2"),
    ],
)
def test_bad_settings(cli_error, settings, message):
    err = cli_error("redraw", write_config(**settings))
    assert err.startswith("linocut: error: face.json: ")
    assert message in err


def test_bad_files(cli_error):
    assert "face.json: No such file" in cli_error("redraw", "face.json")
    with open("face.json", "w") as f:
        f.write("{")
    assert "face.json is not valid JSON" in cli_error("redraw", "face.json")
    with open("face.json", "w") as f:
        f.write("[]")
    assert "face.json: The config must be an object" in cli_error("redraw", "face.json")
