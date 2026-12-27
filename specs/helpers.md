# Helper commands

Commands that help with [redrawing](redraw.md) an image.

## `init`

- [ ] `linocut init <source> <config.json>` finds the main colors of the source and writes a config
      that `linocut redraw` accepts.
- [ ] The darkest color is the first layer, named `outline`. The others follow from the largest area
      to the smallest, named `fill1`, `fill2` and so on.
- [ ] `--colors` sets the number of colors.
- [ ] The config writes its SVG next to itself, with the same name. If the source has that name, the
      SVG gets another name.
- [ ] The command prints each color with its share of the image.

## `paths`

- [ ] `linocut paths <source.svg>` lists the paths of an SVG with their numbers, fills, lengths and
      starting points.
- [ ] `--show N <out.png>` renders the SVG on blue at twice its size, with path N in magenta.
- [ ] A path number that the SVG doesn't have is an error.

## `minify`

- [ ] `linocut minify <svg>...` minifies SVGs in place, with the same settings as a redraw.
- [ ] The command prints the size of each file before and after.
- [ ] If SVGO is missing or can't read a file, the command fails and the file stays as it is.

## `compare`

- [ ] `linocut compare <a> <b> <out.png>` shows two images side by side on blue. Each one is an SVG
      or a raster image.
- [ ] `--width` sets the width of each image in the result.
- [ ] `--crop X0,Y0,X1,Y1` zooms in on an area, in the units of the first image.
- [ ] A crop that isn't four numbers, is empty or lies outside an image is an error.

## Open questions

- Should `init` refuse to overwrite an existing config? It overwrites it without asking, which loses
  edits made by hand.
