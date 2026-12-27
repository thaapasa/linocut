# Architecture

Linocut is a Python package with one command, `linocut`. The code is in `src/linocut/`. `cli.py`
parses the arguments, and each command has a module of its own. The commands share the modules for
files, images, SVGs and minifying. The requirements are in [specs/](specs/README.md), and the
sources of the icon and the social preview images are in
[design/Linocut/](design/Linocut/README.md).

## How a redraw works

A redraw gives every pixel one layer, cleans up that map of layers, and traces each layer into a
path. It works on an image that is `scale` times the size of the source, because the shapes come out
smoother than at the original size.

1. **Load.** An SVG source is rendered, and a raster source is scaled up. On open edges, the pixels
   along the edge are repeated outward, so that the shapes continue past the frame.
2. **Silhouette.** The transparency of the image gives the silhouette. It is drawn whole in the
   outline color, under everything else. The outline is the part of the silhouette that no fill
   covers, so there can be no gap between a fill and its outline.
3. **Classify.** Each pixel gets the layer with the nearest color. The distance is measured in the
   Lab color space, where it is close to how different two colors look.
4. **Smooth.** The mask of each layer is blurred, and each pixel takes the layer with the highest
   value. This smooths all the borders at once, so neighboring layers still meet without gaps.
5. **Edge.** Pixels near the edge of the silhouette go to the outline, so that the outline has no
   breaks.
6. **Seams.** A tracer leaves thin dark lines between fills. Lines thinner than `minLine` go to the
   fills next to them.
7. **Patches.** Patches smaller than `minArea` take the most common layer around them.
8. **Lines.** With `lines`, each dark line that has fill on both sides becomes a mask of its own.
   The fills then close under it, so that you can move or remove the line without leaving a hole.
9. **Fills.** Each fill grows a little under the fills above it, because two shapes that only touch
   show a seam when they are rendered. Holes that only contain upper fills are filled.
10. **Curves.** Potrace turns each mask into curves. The paths are written from the bottom up, with
    the lines last.

## Choices

- **Two sets of SVGO settings.** A redraw must keep one path for each layer and line, so its
  settings turn off merging paths and changing ids. A trace has no such roles and uses the default
  plugins. Linocut always passes a config, because SVGO otherwise uses one from the current folder.
- **SVGO is optional.** It is the only part that needs Node.js, and the SVG is complete without it.
- **SVGs are edited as text.** `paths` and `recolor` number the `<path>` tags in the order of the
  file. Traced SVGs are flat lists of paths, so this needs no XML parser and leaves the rest of the
  file as it was.
- **Rendering uses `resvg_py`**, so that Linocut needs no browser or Node.js to read SVGs.
