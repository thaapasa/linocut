import os
import re

import cv2
import numpy as np
import pytest
from conftest import (
    FACE_LAYERS,
    HAIR,
    OUTLINE,
    SHIRT,
    SKIN,
    assert_color,
    bgra,
    bounds,
    draw_face,
    needs_svgo,
    paths,
    render,
    write_config,
)


def redraw(cli, *options, **settings):
    code, out, err = cli("redraw", write_config(**settings), *options)
    assert (code, err) == (0, "")
    return out


def classes(svg="face.svg"):
    return [p[0] for p in paths(svg)]


def test_layers_become_paths_in_order(cli):
    draw_face()
    out = redraw(cli)
    assert [p[:2] for p in paths("face.svg")] == [("c-outline", OUTLINE), ("c-skin", SKIN), ("c-hair", HAIR)]
    with open("face.svg") as f:
        assert (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 80" width="100" height="80">'
            in f.read()
        )
    assert out.startswith(f"face.svg ({os.path.getsize('face.svg')} bytes)\n")
    assert re.search(rf"  {SKIN}: 2 shapes, \d+ segments", out)


def test_result_looks_like_the_source(cli):
    draw_face()
    redraw(cli)
    img = render("face.svg")
    assert_color(img[12, 50], OUTLINE)
    assert_color(img[22, 50], HAIR)
    assert_color(img[40, 50], SKIN)
    assert_color(img[50, 50], OUTLINE)
    assert img[5, 5, 3] == 0


def test_same_config_gives_the_same_svg(cli):
    draw_face()
    redraw(cli, lines={})
    redraw(cli, lines={}, out="again.svg")
    assert paths("face.svg") == paths("again.svg")


def test_absent_color_gets_no_path(cli):
    draw_face()
    redraw(cli, layers=[*FACE_LAYERS, {"name": "shirt", "color": SHIRT}])
    assert "c-shirt" not in classes()


def test_also_moves_a_color_to_a_layer(cli):
    draw_face()
    redraw(cli, layers=[FACE_LAYERS[0], {**FACE_LAYERS[1], "also": [HAIR]}])
    assert classes() == ["c-outline", "c-skin"]
    assert_color(render("face.svg")[22, 50], SKIN)


def test_fill_reaches_under_the_fill_above(cli):
    draw_face()
    redraw(cli)
    skin, hair = (bounds(p[2]) for p in paths("face.svg")[1:])
    assert skin[0][1] == pytest.approx(27, abs=1)
    assert hair[1][1] == pytest.approx(30, abs=1)


def test_covers_puts_a_layer_completely_under_another(cli):
    draw_face()
    redraw(cli, layers=[FACE_LAYERS[0], {**FACE_LAYERS[1], "covers": ["hair"]}, FACE_LAYERS[2]])
    assert bounds(paths("face.svg")[1][2])[0][1] == pytest.approx(14, abs=1)


def test_seams_and_small_patches_disappear(cli):
    draw_face(mouth=False)
    img = cv2.imread("face.png", cv2.IMREAD_UNCHANGED)
    img[30, 14:86] = bgra(OUTLINE)
    img[45:49, 45:49] = bgra(HAIR)
    cv2.imwrite("face.png", img)
    redraw(cli)
    img = render("face.svg")
    assert_color(img[47, 47], SKIN)
    assert all(img[27:34, 50, 2] > 0x60), "a seam is left"
    redraw(cli, minArea=8)
    assert_color(render("face.svg")[47, 47], HAIR)


def test_lines_become_paths_on_top(cli):
    draw_face()
    out = redraw(cli)
    assert paths("face.svg")[1][2].count("M") == 2, "the mouth is a hole in the skin"
    out = redraw(cli, lines={})
    found = paths("face.svg")
    assert [p[0] for p in found] == ["c-outline", "c-skin", "c-hair", "c-outline"]
    assert "the last 1 paths are lines" in out
    assert found[1][2].count("M") == 1, "the skin closes under the mouth"
    low, high = bounds(found[3][2])
    assert low == pytest.approx([35, 48], abs=1)
    assert high == pytest.approx([65, 52], abs=1)


def test_wide_line_stays_in_the_outline(cli):
    draw_face()
    redraw(cli, lines={"maxWidth": 2})
    assert classes() == ["c-outline", "c-skin", "c-hair"]


def draw_ground(path="face.png"):
    """A ground that runs off the frame on the left, the right and the bottom."""
    img = np.zeros((60, 100, 4), np.uint8)
    img[20:] = bgra(OUTLINE)
    img[24:] = bgra(SKIN)
    cv2.imwrite(path, img)


def test_frame_gets_an_outline_without_open_edges(cli):
    draw_ground()
    redraw(cli)
    assert_color(render("face.svg")[59, 50], OUTLINE)


def test_open_edges_run_past_the_frame(cli):
    draw_ground()
    redraw(cli, openEdges=["left", "right", "bottom"], pad=10)
    img = render("face.svg")
    for y, x in ((59, 50), (40, 0), (40, 99)):
        assert_color(img[y, x], SKIN)
    low, high = bounds(paths("face.svg")[0][2])
    assert low == pytest.approx([-10, 20], abs=1)
    assert high == pytest.approx([110, 70], abs=1)
    with open("face.svg") as f:
        assert 'viewBox="0 0 100 60"' in f.read()


SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 80">
<path fill="{OUTLINE}" d="M10 10h80v60h-80z"/>
<path style="fill:{SKIN}" d="M14 14h72v52h-72z"/>
<path fill="{SKIN}" d="M40 30h20v20h-20z"/>
</svg>"""


def test_svg_source_with_recolor(cli):
    with open("face-src.svg", "w") as f:
        f.write(SVG)
    redraw(cli, src="face-src.svg")
    assert classes() == ["c-outline", "c-skin"]
    redraw(cli, src="face-src.svg", recolor={"2": HAIR})
    assert classes() == ["c-outline", "c-skin", "c-hair"]
    redraw(cli, src="face-src.svg", recolor={"1": HAIR})
    assert_color(render("face.svg")[20, 20], HAIR)
    with open("face-src.svg") as f:
        assert f.read() == SVG, "the source stays as it was"


def test_svg_source_without_a_view_box(cli, cli_error):
    with open("face-src.svg", "w") as f:
        f.write(SVG.replace('viewBox="0 0 100 80"', 'width="100px" height="80"'))
    redraw(cli, src="face-src.svg")
    assert_color(render("face.svg")[40, 20], SKIN)
    with open("face-src.svg", "w") as f:
        f.write(SVG.replace('viewBox="0 0 100 80"', 'width="75pt" height="60pt"'))
    redraw(cli, src="face-src.svg")
    assert_color(render("face.svg")[40, 20], SKIN)
    with open("face-src.svg", "w") as f:
        f.write(SVG.replace('viewBox="0 0 100 80"', 'width="100%"'))
    assert "face-src.svg needs a viewBox" in cli_error("redraw", write_config(src="face-src.svg"))


@pytest.mark.parametrize(
    "size",
    [
        "",
        'width="210mm" height="168mm"',
        'width="80pt" height="64pt"',
        'width="1em" height="1em"',
        "width='24' height='24'",
    ],
)
def test_svg_frame_is_the_view_box(cli, size):
    with open("face-src.svg", "w") as f:
        f.write(SVG.replace("<svg ", f"<svg {size} "))
    redraw(cli, src="face-src.svg")
    low, high = bounds(paths("face.svg")[0][2])
    assert low == pytest.approx([10, 10], abs=0.5)
    assert high == pytest.approx([90, 70], abs=0.5)
    with open("face.svg") as f:
        assert 'viewBox="0 0 100 80" width="100" height="80"' in f.read()


@pytest.mark.parametrize(
    "size",
    [
        'viewBox="0 0 20.25 200.75"',
        'width="20.25" height="200.75"',
        # At the default scale of 4, these widths are not whole pixels.
        'viewBox="0 0 20.1 200"',
        'width="20.37" height="200"',
    ],
)
def test_fractional_size_does_not_stretch_the_drawing(cli, size):
    with open("face-src.svg", "w") as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" {size}>'
            f'<path fill="{OUTLINE}" d="M2 10h16v180h-16z"/>'
            f'<path fill="{SKIN}" d="M5 13h10v174h-10z"/></svg>'
        )
    redraw(cli, src="face-src.svg")
    low, high = bounds(paths("face.svg")[0][2])
    assert low == pytest.approx([2, 10], abs=0.15)
    assert high == pytest.approx([18, 190], abs=0.15)


def test_recolor_beats_css_classes(cli):
    with open("face-src.svg", "w") as f:
        style = f"<style>.a{{fill:{SKIN}}}</style>"
        f.write(
            SVG.replace(
                f'fill="{SKIN}" d="M40', 'class="a" style="opacity:1; fill-rule:evenodd" d="M40'
            ).replace("<path", style + "<path", 1)
        )
    redraw(cli, src="face-src.svg", recolor={"2": HAIR})
    assert classes() == ["c-outline", "c-skin", "c-hair"]
    assert_color(render("face.svg")[40, 50], HAIR)


def test_images_that_an_svg_links_to(cli):
    os.mkdir("art")
    draw_face("art/linked.png")
    with open("art/face.svg", "w") as f:
        f.write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 80"><image href="linked.png" width="100" height="80"/></svg>'
        )
    redraw(cli, src="art/face.svg")
    assert classes() == ["c-outline", "c-skin", "c-hair"]


@pytest.mark.parametrize("kind", ["gray", "bgr", "16-bit"])
def test_other_pixel_formats(cli, kind):
    img = np.full((40, 40, 3), 255, np.uint8)
    img[:10] = 0
    img[25:] = 128
    if kind == "gray":
        img = img[:, :, 0]
    if kind == "16-bit":
        img = img.astype(np.uint16) * 256 + 200
    cv2.imwrite("face.png", img)
    layers = [("ink", "#000000"), ("paper", "#ffffff"), ("gray", "#808080")]
    redraw(cli, layers=[{"name": name, "color": color} for name, color in layers])
    assert classes() == ["c-ink", "c-paper", "c-gray"]
    assert_color(render("face.svg", 40)[18, 20], "#ffffff")
    assert_color(render("face.svg", 40)[32, 20], "#808080")


def test_debug_writes_the_labels(cli):
    draw_face()
    redraw(cli, "--debug", lines={}, scale=2, out="new/folder/face.svg")
    labels = cv2.imread("new/folder/face.svg.labels.png")
    assert labels.shape == (160, 200, 3)
    assert tuple(labels[44, 100]) == bgra(HAIR)[:3]
    assert tuple(labels[100, 100]) == (255, 0, 255)
    assert tuple(labels[0, 0]) == (255, 255, 255)


@needs_svgo
def test_minify_keeps_every_path(cli):
    draw_face()
    redraw(cli, lines={}, out="plain.svg")
    redraw(cli, lines={}, minify=...)
    assert os.path.getsize("face.svg") < os.path.getsize("plain.svg")
    assert classes() == ["c-outline", "c-skin", "c-hair", "c-outline"]
    with open("face.svg") as f:
        assert 'viewBox="0 0 100 80"' in f.read()
    assert np.abs(render("face.svg").astype(int) - render("plain.svg")).mean() < 0.5


def test_without_svgo_the_svg_is_not_minified(cli, no_svgo):
    draw_face()
    code, _, err = cli("redraw", write_config(minify=True))
    assert code == 0
    assert "npm install -g svgo" in err and err.count("\n") == 1
    assert len(paths("face.svg")) == 3
    redraw(cli)


def test_a_broken_svgo_only_gives_a_note(cli, cli_error, fake_svgo):
    fake_svgo("echo 'mise ERROR No version is set for shim: svgo' >&2; exit 1")
    draw_face()
    code, out, err = cli("redraw", write_config(minify=True), "--debug")
    assert code == 0
    assert err.count("\n") == 1
    assert err.startswith("Note: face.svg is not minified.") and "No version is set" in err
    assert "segments" in out
    assert os.path.exists("face.svg.labels.png")
    assert len(paths("face.svg")) == 3
    assert "No version is set" in cli_error("minify", "face.svg")
    fake_svgo("", shebang="#!/no/such/program")
    code, _, err = cli("trace", "face.png", "traced.svg")
    assert (code, err.count("\n")) == (0, 1)
    assert "svgo can't start" in err


def test_source_is_not_overwritten(cli_error):
    with open("face.svg", "w") as f:
        f.write(SVG)
    assert "write over its source" in cli_error("redraw", write_config(src="./face.svg"))
    with open("face.svg") as f:
        assert f.read() == SVG


def test_source_problems(cli_error):
    def error(**settings):
        return cli_error("redraw", write_config(**settings))

    assert "face.png: No such file" in error()
    with open("face.png", "w") as f:
        f.write("not an image")
    assert "Can't read face.png as an image" in error()
    open("face.png", "w").close()
    assert "Can't read face.png as an image" in error()
    cv2.imwrite("face.png", np.zeros((20, 20, 4), np.uint8))
    assert "face.png has no opaque pixels" in error()
    draw_face()
    assert "recolor needs an SVG source" in error(recolor={"0": HAIR})
    with open("bad.svg", "w") as f:
        f.write(SVG[:-10])
    assert "Can't render bad.svg" in error(src="bad.svg")
    with open("bad.svg", "wb") as f:
        f.write(b"\xff\xfe\x00")
    assert "bad.svg is not a UTF-8" in error(src="bad.svg")
    with open("bad.svg", "w") as f:
        f.write(SVG)
    assert "bad.svg has no path 3" in error(src="bad.svg", recolor={"3": HAIR})
    os.mkdir("folder.svg")
    assert "folder.svg: Is a directory" in error(out="folder.svg")


@needs_svgo
def test_svgo_config_in_the_folder_is_not_used(cli):
    draw_face()
    redraw(cli, minify=True)
    before = paths("face.svg")
    with open("svgo.config.mjs", "w") as f:
        f.write("export default { plugins: ['removeAttrs'], floatPrecision: 0 };")
    redraw(cli, minify=True)
    assert paths("face.svg") == before
