"""Redraws an image as an SVG with one silhouette in the outline color and one
path per fill color on top of it.

ARCHITECTURE.md explains the steps. In the arrays of labels, each pixel has the
index of its layer, and -1 is the background.
"""

import os

import cv2
import numpy as np
import potrace

from linocut.colors import hex_bgr, to_lab
from linocut.errors import LinocutError
from linocut.files import read_text, same_file, write_text
from linocut.images import read_image, render_svg, write_png
from linocut.minify import KEEP_PATHS, minify_output
from linocut.svg import is_svg, recolor_paths, svg_size


def load_source(src, scale, recolor=None):
    """Returns the BGRA work image and the size of the output frame."""
    if is_svg(src):
        text = read_text(src)
        w, h = svg_size(text, src)
        if recolor:
            text = recolor_paths(text, recolor, src)
        return render_svg(text, src, max(1, round(w * scale))), w, h
    if recolor:
        raise LinocutError(f"recolor needs an SVG source, and {src} is not one")
    img = read_image(src)
    h, w = img.shape[:2]
    return cv2.resize(img, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC), w, h


def blur(mask, sigma):
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma)


def disk(r):
    r = max(1, round(r))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def dilate(mask, kernel):
    return cv2.dilate(mask.astype(np.uint8), kernel).astype(bool)


def ring_around(patch):
    """The pixels next to a patch, outside it."""
    return dilate(patch, np.ones((3, 3), np.uint8)) & ~patch


def components(mask, connectivity):
    """Returns the image of component numbers, and the number, box and area of
    each connected component."""
    count, comp, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=connectivity)
    return comp, [(k, *(int(v) for v in stats[k])) for k in range(1, count)]


def inside_distance(mask):
    """Distance of each pixel of the mask to the nearest pixel outside it."""
    padded = np.pad(mask, 1).astype(np.uint8)
    return cv2.distanceTransform(padded, cv2.DIST_L2, 5)[1:-1, 1:-1]


def argmax_blurred(label, n, sigma, where):
    """Smooths the borders between layers: blurs the mask of each layer and
    gives every pixel the layer with the highest value."""
    best = np.full(label.shape, -1.0, np.float32)
    out = np.full(label.shape, -1, np.int32)
    for i in range(n):
        b = blur(label == i, sigma)
        take = b > best
        best[take] = b[take]
        out[take] = i
    return np.where(where, out, -1)


def classify(img, layers):
    """Gives each pixel the layer of the nearest source color, in Lab."""
    lab = cv2.cvtColor(img[:, :, :3], cv2.COLOR_BGR2LAB).astype(np.float32)
    best = np.full(lab.shape[:2], np.inf, np.float32)
    label = np.zeros(lab.shape[:2], np.int32)
    for i, layer in enumerate(layers):
        for ref in to_lab([hex_bgr(c) for c in [layer.color, *layer.also]]):
            d = ((lab - ref) ** 2).sum(-1)
            take = d < best
            best[take] = d[take]
            label[take] = i
    return label


def remove_seams(label, n, sil, min_line):
    """Gives thin outline-colored lines between fills to the fills. They are
    seams from tracing."""
    kernel = disk(min_line / 2)
    outline = (label == 0).astype(np.uint8)
    thin = (outline > 0) & ~cv2.morphologyEx(outline, cv2.MORPH_OPEN, kernel).astype(bool)
    thin &= ~(cv2.erode(sil.astype(np.uint8), kernel) == 0)
    if thin.any():
        fills = argmax_blurred(np.where(label > 0, label, -1), n, min_line, sil)
        take = thin & (fills > 0)
        label[take] = fills[take]


def remove_patches(label, n, min_area):
    """Gives small patches the most common layer around them."""
    # A patch can turn into a part of another small patch, so go around again.
    for _ in range(3):
        changed = False
        for i in range(n):
            comp, found = components(label == i, connectivity=8)
            for k, x, y, w, h, area in found:
                if area >= min_area:
                    continue
                box = np.s_[max(0, y - 1) : y + h + 1, max(0, x - 1) : x + w + 1]
                patch = comp[box] == k
                around = label[box][ring_around(patch)]
                around = around[around >= 0]
                if len(around):
                    label[box][patch] = np.bincount(around, minlength=n).argmax()
                    changed = True
        if not changed:
            break


def split_lines(label, n, sil, opts, scale):
    """Finds the lines inside the outline, and closes the fills under them, so
    that a line can move or go away without a hole. Returns their masks."""
    outline = (label == 0).astype(np.uint8)
    max_width = opts.max_width * scale
    # A line has a fill on both sides, so closing the fills covers it. The
    # outline along the edge has the background on one side and stays.
    fills = (label > 0).astype(np.uint8)
    closed = cv2.morphologyEx(fills, cv2.MORPH_CLOSE, disk(max_width / 2)).astype(bool)
    inner = (outline > 0) & closed
    half_width = cv2.distanceTransform(outline, cv2.DIST_L2, 5)
    lines = []
    comp, found = components(inner, connectivity=8)
    for k, x, y, w, h, area in found:
        box = np.s_[y : y + h, x : x + w]
        line = comp[box] == k
        if area < opts.min_area * scale * scale or 2 * half_width[box][line].max() > max_width:
            continue
        # A line lies in the fills, so most of its border is fill. A sliver off
        # the side of the outline borders the rest of the outline.
        wide = np.s_[max(0, y - 2) : y + h + 2, max(0, x - 2) : x + w + 2]
        if (label[wide][ring_around(comp[wide] == k)] > 0).mean() < opts.min_fill:
            continue
        mask = np.zeros_like(inner)
        mask[box] = line
        lines.append(mask)
    if not lines:
        return []
    under = argmax_blurred(np.where(label > 0, label, -1), n, max_width, sil)
    take = np.any(lines, axis=0) & (under > 0)
    label[take] = under[take]
    # Each line reaches a little into the outline around it, so that no seam
    # shows where it meets the outline along the edge.
    grow = disk(opts.overlap * scale)
    return [line | (dilate(line, grow) & (outline > 0)) for line in lines]


def fill_mask(label, i, layers, under):
    """The shape of a fill, with the parts that go under the fills above it.
    Returns None if the fill has no pixels."""
    own = label == i
    if not own.any():
        return None
    # The fill reaches under the fills above it, so that no seam shows.
    mask = own | (dilate(own, under) & (label > i))
    covers = [j for j, layer in enumerate(layers) if layer.name in layers[i].covers]
    if covers:
        _, comp = cv2.connectedComponents((own | np.isin(label, covers)).astype(np.uint8), connectivity=8)
        keep = np.unique(comp[own])
        mask |= np.isin(comp, keep[keep > 0])
    # Holes with only upper fills in them are filled too.
    comp, found = components(~mask, connectivity=4)
    for k, x, y, w, h, _ in found:
        if x == 0 or y == 0 or x + w == mask.shape[1] or y + h == mask.shape[0]:
            continue
        box = np.s_[y : y + h, x : x + w]
        hole = comp[box] == k
        if (label[box][hole] > i).all():
            mask[box] |= hole
    return mask


class Drawing:
    """Traces masks of the work image into the paths of the output."""

    def __init__(self, cfg, left, top):
        self.cfg = cfg
        self.left = left
        self.top = top
        self.tags = []
        self.report = []

    def add(self, layer, mask):
        d, shapes, segments = self.trace(mask)
        self.tags.append(f'<path class="c-{layer.name}" fill="{layer.color}" d="{d}"/>')
        self.report.append(f"  {layer.color}: {shapes} shapes, {segments} segments")

    def trace(self, mask):
        curves = potrace.Bitmap(~mask).trace(
            turdsize=self.cfg.speckle,
            alphamax=self.cfg.alphamax,
            opticurve=True,
            opttolerance=self.cfg.opttolerance,
        )

        scale = self.cfg.scale
        left, top = self.left / scale, self.top / scale

        def pt(p):
            return f"{p.x / scale - left:.1f} {p.y / scale - top:.1f}"

        d = ""
        for curve in curves:
            d += "M" + pt(curve.start_point)
            for seg in curve.segments:
                if seg.is_corner:
                    d += f"L{pt(seg.c)}L{pt(seg.end_point)}"
                else:
                    d += f"C{pt(seg.c1)} {pt(seg.c2)} {pt(seg.end_point)}"
            d += "Z"
        shapes, segments = d.count("M"), d.count("C") + d.count("L")
        for end in " CLZ":
            d = d.replace(".0" + end, end)
        return d, shapes, segments

    def svg(self, w, h):
        frame = f'viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}"'
        return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" {frame}>', *self.tags, "</svg>", ""])


def write_labels(path, label, layers, lines):
    """Writes an image that shows the layer of every pixel."""
    # The background has the label -1, which picks the last color.
    colors = np.array([hex_bgr(layer.color) for layer in layers] + [[255, 255, 255]], np.uint8)
    img = colors[label]
    # The lines show in magenta, because their pixels went to the fills.
    for line in lines:
        img[line] = (255, 0, 255)
    write_png(path, img)


def redraw(cfg, debug=False):
    if same_file(cfg.src, cfg.out):
        raise LinocutError(f"The redraw would write over its source, {cfg.src}. Change src or out")
    scale, layers, n = cfg.scale, cfg.layers, len(cfg.layers)
    img, w, h = load_source(cfg.src, scale, cfg.recolor)
    # An open edge gets the pixels along it repeated outward, so that the
    # shapes run on past it and no outline forms along the frame.
    pad = int(cfg.pad * scale)
    top, bottom, left, right = [pad if e in cfg.open_edges else 0 for e in ("top", "bottom", "left", "right")]
    if cfg.open_edges:
        img = cv2.copyMakeBorder(img, top, bottom, left, right, cv2.BORDER_REPLICATE)

    smooth = cfg.smooth * scale
    alpha = img[:, :, 3].astype(np.float32) / 255
    sil = blur(alpha, smooth / 2) > 0.5
    if not sil.any():
        raise LinocutError(f"{cfg.src} has no opaque pixels")
    label = argmax_blurred(np.where(sil, classify(img, layers), -1), n, smooth, sil)

    # Fills stay inside the silhouette, so the outline runs all the way round.
    if cfg.edge > 0:
        label[sil & (inside_distance(sil) <= cfg.edge * scale)] = 0
    if cfg.min_line > 0 and n > 1:
        remove_seams(label, n, sil, cfg.min_line * scale)
    remove_patches(label, n, cfg.min_area * scale * scale)
    lines = split_lines(label, n, sil, cfg.lines, scale) if cfg.lines and n > 1 else []

    drawing = Drawing(cfg, left, top)
    drawing.add(layers[0], sil)
    under = disk(cfg.under * scale)
    for i in range(1, n):
        mask = fill_mask(label, i, layers, under)
        if mask is not None:
            drawing.add(layers[i], mask)
    for line in lines:
        drawing.add(layers[0], line)

    write_text(cfg.out, drawing.svg(w, h))
    if cfg.minify:
        minify_output(cfg.out, KEEP_PATHS)
    if debug:
        write_labels(cfg.out + ".labels.png", label, layers, lines)
    print(f"{cfg.out} ({os.path.getsize(cfg.out)} bytes)")
    for row in drawing.report:
        print(row)
    if lines:
        print(f"  the last {len(lines)} paths are lines")
