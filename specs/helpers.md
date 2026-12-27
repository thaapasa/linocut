# Helper commands

Commands that help with [redrawing](redraw.md) an image.

## `init`

- [x] `linocut init <source> <config.json>` finds the main colors of the source and writes a config
      that `linocut redraw` accepts.
- [x] The darkest color is the first layer, named `outline`. The others follow from the largest area
      to the smallest, named `fill1`, `fill2` and so on.
- [x] `--colors` sets the highest number of colors. Each color is in the config once.
- [x] If the config exists, the command fails and the file stays as it is. With `--force`, the
      command writes over it.
- [x] The config writes its SVG next to itself, with the same name. If the source has that name, the
      SVG gets another name.
- [x] The command prints each color with its share of the image.

## `paths`

- [x] `linocut paths <source.svg>` lists the paths of an SVG with their numbers, fills, lengths and
      starting points.
- [x] `--show N <out.png>` renders the SVG on blue at twice its size, with path N in magenta.
- [x] A path number that the SVG doesn't have is an error.

## `minify`

- [x] `linocut minify <svg>...` minifies SVGs in place, with the same settings as a redraw.
- [x] The command prints the size of each file before and after.
- [x] If SVGO is missing or can't read a file, the command fails and the file stays as it is.

## `compare`

- [x] `linocut compare <a> <b> <out.png>` shows two images side by side on blue. Each one is an SVG
      or a raster image.
- [x] `--width` sets the width of each image in the result.
- [x] `--crop X0,Y0,X1,Y1` zooms in on an area, in the units of the first image.
- [x] A crop that isn't four numbers, is empty or lies outside an image is an error.
