# Linocut

<img src="assets/icon/linocut.svg" alt="Linocut icon: a gouge carving a leaf" width="128" height="128">

Linocut is a command-line tool that turns images into clean, layered SVGs. It has two ways to do it:

- `linocut redraw` makes an SVG that is easy to edit and recolor. It draws one silhouette in the
  outline color, and one path for each fill color on top of it. Each path has a class with the role
  of its color, such as `c-skin`. You pick the colors in a small config.
- `linocut trace` follows the image as it is, with
  [VTracer](https://github.com/visioncortex/vtracer). It needs no config, but the paths have no
  roles.

Use `redraw` for flat art with outlines, such as cartoon characters, icons and props. Use `trace`
for art that is painted with texture, or when the redraw loses detail. If you aren't sure, make both
and compare them.

## Install

You need [uv](https://docs.astral.sh/uv/). On macOS you need version 15 or later, because OpenCV has
no ready-made packages for older ones.

```sh
uv tool install git+https://github.com/thaapasa/linocut
```

Or, to install it with [mise](https://mise.jdx.dev/), which also uses uv:

```sh
mise use -g pipx:thaapasa/linocut
```

To run Linocut once without installing it:

```sh
uvx --from git+https://github.com/thaapasa/linocut linocut --help
```

Linocut minifies its SVGs with [SVGO](https://svgo.dev/), if the `svgo` command is on your `PATH`.
Without it you get the same drawing in a larger file. Versions 3 and 4 work. SVGO needs Node.js:

```sh
npm install -g svgo
```

### Skill for coding agents

[skills/linocut](skills/linocut/SKILL.md) is an [Agent Skill](https://agentskills.io) that teaches a
coding agent, such as Claude Code, when and how to use Linocut. To install it with the
[skills](https://github.com/vercel-labs/skills) command, which needs Node.js:

```sh
npx skills add thaapasa/linocut
```

You can also copy the `skills/linocut` folder to the skills folder of your agent, such as
`~/.claude/skills`. The skill doesn't include the `linocut` command, so install that too.

## Quick start

To trace an image:

```sh
linocut trace castle.png castle.svg
```

If two colors merge in the trace, name the colors yourself, such as
`--palette '#3a2410,#f8c48c,#e01010'`.

To redraw an image, start with a PNG that has a transparent background, or with an SVG:

```sh
linocut init fox.png fox.json
linocut redraw fox.json
linocut compare fox.png fox.svg compare.png
```

This first redraw is only a starting point. To get a good result, edit the layers in the config, as
the next section describes.

`linocut --help` lists the commands, and `linocut <command> --help` shows their options.

## The redraw workflow

1. Write a starting config with `linocut init`. It finds the main colors of the image. The darkest
   one becomes the outline, and the rest become fills, from the largest area down. It looks for 6
   colors. If the drawing has more, use `--colors`, such as
   `linocut init fox.png fox.json --colors 9`.

2. Edit the layers in the config. This step decides how the result looks:

   - Keep one layer for each color that the drawing should have.
   - Name each layer after the role of the color, such as `skin`, `shirt` or `shirt-logo`. In a set
     of drawings, use the same name for the same role.
   - Put the shades of a color in the `also` list of its layer.
   - Put dark colors that draw lines in the outline layer, which is the first one.
   - Check that the first layer is the outline. If a small detail, such as a pupil, is darker than
     the outline, `init` puts it first.
   - Order the layers from the bottom up. An eye goes above the skin.
   - If a layer should continue under a layer above it, such as a shirt under its stripes, name the
     upper layer in `covers`.
   - To make each line inside the outline its own path, such as a mouth or a crease, add
     `"lines": {}`.

   The result looks like this:

   ```json
   {
     "src": "fox.png",
     "out": "fox.svg",
     "layers": [
       { "name": "outline", "color": "#422517", "also": ["#5c330e"] },
       { "name": "fur", "color": "#e8792b", "also": ["#c7601c"] },
       { "name": "eye", "color": "#f7f7f5" }
     ],
     "lines": {}
   }
   ```

3. Redraw the image with `linocut redraw fox.json`.

4. Compare the result with the source. `--crop` zooms in on a detail. It takes the left, top, right
   and bottom edges, in the units of the first image:

   ```sh
   linocut compare fox.png fox.svg compare.png --width 1200 --crop 150,150,300,300
   ```

5. Change the config and redraw until the result matches. If a color goes to the wrong layer, run
   `linocut redraw fox.json --debug`. It writes `fox.svg.labels.png`, which shows the layer of every
   pixel.

`linocut redraw --help` lists every setting with its default. The paths in a config are relative to
the folder where you run the command, not to the config.

### Using the colors

When the SVG is inline in a web page, CSS can change its colors by their roles:

```css
.c-skin {
  fill: #c68642;
}
```

### Editing the SVG with a script

If a script of your own changes the SVG after the redraw, set `"minify": false` in the config. Then
minify the final file, which keeps its paths, classes and ids:

```sh
linocut minify fox.svg
```

### Redrawing an SVG

You can also redraw an SVG, such as an earlier trace. If it uses one color for two roles, find the
paths with `linocut paths`, and give some of them a new color with `recolor` in the config:

```sh
linocut paths fox-traced.svg
linocut paths fox-traced.svg --show 12 path-12.png
```

Use `recolor` also when two roles have almost the same color, such as the white of an eye and a
white collar. Give one of them a clearly different color. In a PNG, change the color in the image.

`recolor` works on whole paths, so it can't split a path that draws two things.

### Drawings that run off the frame

A background image often continues past its edges. List those edges in `openEdges`, such as
`["left", "right", "bottom"]`. Otherwise the edge of the frame gets an outline.

If the drawing has no outline at all, set `"edge": 0` at the top level of the config, and use the
darkest fill as the first layer.

## Limits

- Linocut doesn't fix shapes that are wrong in the source. A clean source gives a clean result.
- An image without transparency is one large silhouette. Remove its background first.
- A line between two fills that is thinner than `minLine` counts as a seam and disappears. For a
  drawing with fine lines, lower it.
- With `lines`, a line that is wider than `lines.maxWidth` stays part of the outline. So does the
  end of a line that runs into the outer outline.
- In a small drawing, thin lines can disappear. Raise `scale`, and lower `minLine` and `smooth`.
- A patch smaller than `minArea` takes the color around it. To keep small details, lower it.
- A fill that is as dark as the outline, such as black hair, merges with the outline.
- A fine pattern, such as plaid, comes out as blotches.
- A line path is a filled shape, not a stroke. To make a line thicker, you edit its shape.
- `linocut paths` reads the fill from the path itself. If a group or a CSS class sets the color, the
  list shows black.
- A large, detailed image can take minutes. While you try settings, use `"scale": 2`.

## Development

[mise](https://mise.jdx.dev/) installs the tools and the packages, and runs the checks:

```sh
mise install
mise run test
```

[ARCHITECTURE.md](ARCHITECTURE.md) explains how a redraw works, and [specs/](specs/README.md) lists
the requirements.

## License

Linocut is free software under the [GNU General Public License](LICENSE), version 3 or later. It
uses potracer, which is under version 2 or later of that license, and OpenCV, whose Apache 2.0
license is compatible only with version 3. The license doesn't cover the SVGs that you make with
Linocut.
