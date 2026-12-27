# Trace

`linocut trace <input> <output.svg>` traces an image with VTracer. It keeps more detail than
[a redraw](redraw.md), but the paths have no roles and the layers are not clean.

- [ ] User can trace a PNG or a JPEG image to an SVG.
- [ ] `--palette` sets the colors of the result, as a comma-separated list such as
      `'#2a1a08,#f8b866'`.
- [ ] Without a palette, `--max-colors` sets the highest number of colors.
- [ ] `--speckle` sets the size below which patches are dropped.
- [ ] `--simplify` sets how far the curves can be from the shapes in the image.
- [ ] The SVG is minified with [SVGO](cli.md) and its default plugins.
- [ ] The command prints the path and the size of the SVG.
- [ ] A bad color or an option value out of its range is an error.
- [ ] The output works as the source of a redraw.
