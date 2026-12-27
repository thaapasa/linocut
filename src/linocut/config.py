"""The config of a redraw: its settings, defaults and checks."""

import math
import re
from dataclasses import dataclass, field

from linocut.colors import parse_color
from linocut.errors import LinocutError
from linocut.files import read_json
from linocut.svg import is_svg

REFERENCE = """\
The config is a JSON file. Paths in it are relative to the current folder, and
sizes are in pixels of the output unless the line says otherwise.

  src           A PNG with a transparent background, or an SVG.
  out           The SVG to write.
  layers        The colors from the bottom up. The first layer is the outline.
                Each layer has:
                  name    The role of the color, in kebab case. The path gets
                          the class c-<name>.
                  color   The fill of the layer in the output.
                  also    Other source colors that belong to this layer.
                  covers  Names of layers above this one that it lies under
                          completely, such as a shirt under its stripes.
  scale         Work at this many times the size of the source, as a whole
                number (4).
  smooth        How much to smooth the edges (0.75).
  minLine       Outline-colored lines thinner than this between two fills are
                seams and go to the fills (1.5).
  edge          Fills stay this far inside the silhouette (1.5).
  under         A fill reaches this far under the fills above it (3).
  minArea       Patches with a smaller area than this take the color around
                them, in square pixels (40).
  speckle       Potrace drops paths with a smaller area than this, in square
                pixels of the work image (20).
  alphamax      The corner threshold of Potrace. Higher means rounder (1.1).
  opttolerance  The curve tolerance of Potrace. Higher means fewer nodes (1.5).
  openEdges     The edges of the frame that the image runs off, such as
                ["left", "right", "bottom"] for a background layer. Without
                it, the edge of the frame gets an outline. The paths reach past
                the frame there, and the viewBox hides it.
  pad           How far past an open edge the paths reach (24).
  minify        Minify the SVG with SVGO (true). The paths and their classes
                stay as they are.
  recolor       For an SVG source: new fills for some of its paths, by the
                number that "linocut paths" shows, such as {"12": "#422517"}.
                Use it when the source draws two roles in one color.
  lines         Make each line inside the outline its own path, such as a
                mouth, a crease or the border between the hair and the face.
                The line is drawn on top of the fills, which close under it.
                Off by default, and {} turns it on. An object with:
                  maxWidth  Wider dark areas stay part of the outline (8).
                  minArea   Lines with a smaller area stay part of the
                            outline, in square pixels (10).
                  minFill   The share of the border of a line that must be
                            fill, not outline (0.85).
                  overlap   How far a line reaches into the outline where they
                            meet (1).
"""

# The default of a setting that has none.
REQUIRED = object()

EDGES = ("top", "bottom", "left", "right")


@dataclass
class Layer:
    name: str
    color: str
    also: list[str] = field(default_factory=list)
    covers: list[str] = field(default_factory=list)


@dataclass
class Lines:
    max_width: float
    min_area: float
    min_fill: float
    overlap: float


@dataclass
class Config:
    src: str
    out: str
    layers: list[Layer]
    scale: int
    smooth: float
    min_line: float
    edge: float
    under: float
    min_area: float
    speckle: float
    alphamax: float
    opttolerance: float
    open_edges: list[str]
    pad: float
    minify: bool
    recolor: dict[int, str]
    lines: Lines | None


class Settings:
    """Reads and checks the values of one JSON object. The place says where the
    object is in the config, for errors."""

    def __init__(self, raw, place=""):
        self.raw = raw
        self.place = place
        self.known = set()
        if not isinstance(raw, dict):
            raise LinocutError(f"{place or 'The config'} must be an object")

    def label(self, key):
        return f"{self.place}.{key}" if self.place else key

    def get(self, key, kind, expected, default=REQUIRED):
        """Returns the value, or the default if it is missing or null."""
        self.known.add(key)
        if self.raw.get(key) is None:
            if default is REQUIRED:
                raise LinocutError(f"{self.label(key)} is missing")
            return default
        value = self.raw[key]
        if not isinstance(value, kind):
            raise LinocutError(f"{self.label(key)} must be {expected}")
        return value

    def check_unknown(self):
        """Fails if the object has a key that no other method asked for."""
        for key in self.raw:
            if key not in self.known:
                raise LinocutError(f"there is no setting named {self.label(key)}")

    def text(self, key):
        value = self.get(key, str, "a string")
        if not value:
            raise LinocutError(f"{self.label(key)} is empty")
        return value

    def number(self, key, default, low=0.0, high=math.inf, above=False):
        """A number from low to high. With above, low itself is too low."""
        value = self.get(key, (int, float), "a number", default)
        if isinstance(value, bool) or not math.isfinite(value):
            raise LinocutError(f"{self.label(key)} must be a number")
        if value < low or value > high or (above and value == low):
            limit = f"greater than {low:g}" if above else f"at least {low:g}"
            limit += f" and at most {high:g}" if high < math.inf else ""
            raise LinocutError(f"{self.label(key)} must be {limit}, not {value:g}")
        return value

    def texts(self, key):
        values = self.get(key, list, "a list of strings", [])
        if not all(isinstance(v, str) for v in values):
            raise LinocutError(f"{self.label(key)} must be a list of strings")
        return values

    def color(self, value, key):
        try:
            return parse_color(value)
        except LinocutError as e:
            raise LinocutError(f"{self.label(key)}: {e}") from None


def parse_layers(settings):
    raw = settings.get("layers", list, "a list of layers")
    if not raw:
        raise LinocutError("layers is empty")
    layers = []
    for i, item in enumerate(raw):
        layer = Settings(item, f"layers[{i}]")
        name = layer.text("name")
        if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", name):
            raise LinocutError(f"{layer.label('name')} must be in kebab case, such as shirt-logo: {name!r}")
        layers.append(
            Layer(
                name=name,
                color=layer.color(layer.get("color", str, "a color such as #f8b866"), "color"),
                also=[layer.color(c, "also") for c in layer.texts("also")],
                covers=layer.texts("covers"),
            )
        )
        layer.check_unknown()
    names = {layer.name for layer in layers}
    for i, layer in enumerate(layers):
        for name in layer.covers:
            if name not in names:
                raise LinocutError(f"layers[{i}].covers: there is no layer named {name!r}")
    return layers


def parse_lines(settings):
    raw = settings.get("lines", dict, "an object", None)
    if raw is None:
        return None
    lines = Settings(raw, "lines")
    parsed = Lines(
        max_width=lines.number("maxWidth", 8, above=True),
        min_area=lines.number("minArea", 10),
        min_fill=lines.number("minFill", 0.85, high=1),
        overlap=lines.number("overlap", 1),
    )
    lines.check_unknown()
    return parsed


def parse_recolor(settings):
    recolor = {}
    for key, value in settings.get("recolor", dict, "an object", {}).items():
        if not re.fullmatch(r"0|[1-9][0-9]*", key):
            raise LinocutError(f"recolor: {key!r} is not a path number")
        recolor[int(key)] = settings.color(value, f"recolor.{key}")
    return recolor


def parse_config(raw):
    settings = Settings(raw)
    open_edges = settings.texts("openEdges")
    for edge in open_edges:
        if edge not in EDGES:
            raise LinocutError(f"openEdges: {edge!r} is not one of {', '.join(EDGES)}")
    out = settings.text("out")
    if not is_svg(out):
        raise LinocutError(f"out must be a file that ends in .svg, not {out}")
    scale = settings.number("scale", 4, low=1)
    if scale != int(scale):
        raise LinocutError(f"scale must be a whole number, not {scale:g}")
    config = Config(
        src=settings.text("src"),
        out=out,
        layers=parse_layers(settings),
        scale=int(scale),
        smooth=settings.number("smooth", 0.75, above=True),
        min_line=settings.number("minLine", 1.5),
        edge=settings.number("edge", 1.5),
        under=settings.number("under", 3),
        min_area=settings.number("minArea", 40),
        speckle=settings.number("speckle", 20),
        alphamax=settings.number("alphamax", 1.1),
        opttolerance=settings.number("opttolerance", 1.5),
        open_edges=open_edges,
        pad=settings.number("pad", 24),
        minify=settings.get("minify", bool, "true or false", True),
        recolor=parse_recolor(settings),
        lines=parse_lines(settings),
    )
    settings.check_unknown()
    return config


def read_config(path):
    raw = read_json(path)
    try:
        return parse_config(raw)
    except LinocutError as e:
        raise LinocutError(f"{path}: {e}") from None
