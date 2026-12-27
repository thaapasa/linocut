# Redraw

`linocut redraw <config.json>` turns flat art into an SVG that is easy to edit and recolor. A JSON
config lists the colors of the image as layers. `linocut redraw --help` lists the settings and their
defaults.

## Input

- [x] The source is a PNG with a transparent background, or an SVG. Other raster images and
      grayscale images work too, but an image without transparency gets an outline around the whole
      frame.
- [x] An SVG source needs a `viewBox`, or a `width` and a `height` in a fixed unit such as px or mm.
      If it has both, the `viewBox` is the frame.
- [x] The paths in the config are relative to the current folder.
- [x] Every setting except `src`, `out` and `layers` has a default.
- [x] `recolor` gives new fills to paths of an SVG source, by the numbers that
      [`linocut paths`](helpers.md) shows.
- [x] Redrawing the same source with the same config gives the same SVG.
- [x] A config keeps giving the same drawing in later versions of Linocut. The notation in the SVG
      and tiny details can change with the versions of SVGO and OpenCV. A change that breaks this is
      possible, but only as a deliberate decision.

## Output

- [x] The first path is the silhouette of the image in the color of the first layer. After it comes
      one path for each other layer, in the order of the config.
- [x] A layer whose color isn't in the image gets no path.
- [x] Each path has the class `c-<name>` with the name of its layer, and the color of the layer. The
      minifying can write the color another way, such as `red`, or leave out black, which is the
      default.
- [x] The `viewBox`, the width and the height of the SVG are the size of the source.
- [x] A fill reaches under the fills above it, so that no seam shows between them.
- [x] A layer with `covers` lies completely under the layers that it names.
- [x] Thin seams between fills and small patches go to the fills around them.
- [x] With `lines`, each line inside the outline is its own path, after the fills, if it is within
      the limits that the `lines` settings give. It has the class and the color of the first layer,
      and the fills close under it.
- [x] On the edges in `openEdges`, the shapes run past the frame and get no outline.
- [x] The SVG is minified with [SVGO](cli.md), unless `minify` is `false`. The minifying never
      merges paths or changes ids.
- [x] The command prints the size of the SVG, and the number of shapes and segments in each path.
- [x] `--debug` also writes `<out>.labels.png`, which shows the layer of every pixel, with the lines
      in magenta.

## Errors

- [x] A config with a missing key, a value of the wrong type or out of its range, a bad color, a bad
      layer name, an unknown edge or an unknown layer in `covers` is an error that names the
      setting.
- [x] A setting that Linocut doesn't know, such as a misspelled one, is an error. This also covers
      the settings of a layer and of `lines`.
- [x] A path number in `recolor` that the source doesn't have is an error.
- [x] An `out` that doesn't end in `.svg` is an error.
- [x] A config whose `out` is its own `src` is an error, because the redraw would destroy the
      source.
- [x] A source with no opaque pixels is an error.

## Not required

- Fixing shapes that are wrong in the source. A clean source gives a clean result.
- Art that is painted with texture. Use [`linocut trace`](trace.md) for it.
