# Redraw

`linocut redraw <config.json>` turns flat art into an SVG that is easy to edit and recolor. A JSON
config lists the colors of the image as layers. `linocut redraw --help` lists the settings and their
defaults.

## Input

- [ ] The source is a PNG with a transparent background, or an SVG. Other raster images and
      grayscale images work too, but an image without transparency gets an outline around the whole
      frame.
- [ ] An SVG source needs a `viewBox`, or a `width` and a `height` in pixels.
- [ ] The paths in the config are relative to the current folder.
- [ ] Every setting except `src`, `out` and `layers` has a default.
- [ ] `recolor` gives new fills to paths of an SVG source, by the numbers that
      [`linocut paths`](helpers.md) shows.
- [ ] Redrawing the same source with the same config gives the same SVG.

## Output

- [ ] The first path is the silhouette of the image in the color of the first layer. After it comes
      one path for each other layer, in the order of the config.
- [ ] A layer whose color isn't in the image gets no path.
- [ ] Each path has the class `c-<name>` with the name of its layer, and the fill of the layer.
- [ ] The `viewBox`, the width and the height of the SVG are the size of the source.
- [ ] A fill reaches under the fills above it, so that no seam shows between them.
- [ ] A layer with `covers` lies completely under the layers that it names.
- [ ] Thin seams between fills and small patches go to the fills around them.
- [ ] With `lines`, each line inside the outline is its own path, after the fills. It has the class
      and the color of the first layer, and the fills close under it.
- [ ] On the edges in `openEdges`, the shapes run past the frame and get no outline.
- [ ] The SVG is minified with [SVGO](cli.md), unless `minify` is `false`. The minifying never
      merges paths or changes ids.
- [ ] The command prints the size of the SVG, and the number of shapes and segments in each path.
- [ ] `--debug` also writes `<out>.labels.png`, which shows the layer of every pixel, with the lines
      in magenta.

## Errors

- [ ] A config with a missing key, a value of the wrong type or out of its range, a bad color, a bad
      layer name, an unknown edge or an unknown layer in `covers` is an error that names the
      setting.
- [ ] A path number in `recolor` that the source doesn't have is an error.
- [ ] A config whose `out` is its own `src` is an error, because the redraw would destroy the
      source.
- [ ] A source with no opaque pixels is an error.

## Not required

- Fixing shapes that are wrong in the source. A clean source gives a clean result.
- Art that is painted with texture. Use [`linocut trace`](trace.md) for it.

## Open questions

- Should an unknown key in the config, such as a misspelled setting, give a warning or an error? It
  is ignored without a message.
