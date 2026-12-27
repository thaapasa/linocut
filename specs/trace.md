# Trace

`linocut trace <input> <output.svg>` traces an image with VTracer. It keeps more detail than
[a redraw](redraw.md), but the paths have no roles and the layers are not clean.

- [x] User can trace a PNG or a JPEG image to an SVG.
- [x] `--palette` sets the colors of the result, as a comma-separated list such as
      `'#2a1a08,#f8b866'`.
- [x] Without a palette, `--max-colors` sets the highest number of colors.
- [x] `--speckle` sets the size below which patches are dropped.
- [x] `--simplify` sets how far the curves can be from the shapes in the image.
- [x] The SVG is minified with [SVGO](cli.md) and its default plugins.
- [x] The command prints the path and the size of the SVG.
- [x] A bad color or an option value out of its range is an error.
- [x] An image that is fully transparent is an error.
- [x] The output works as the source of a redraw.
