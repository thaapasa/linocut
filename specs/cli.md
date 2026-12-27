# CLI and packaging

How Linocut is installed, and what its commands have in common.

## Installation

- [x] User can install the `linocut` command with
      `uv tool install git+https://github.com/thaapasa/linocut`, or run it with `uvx` without
      installing it.
- [x] User can install the `linocut` command with `mise use -g pipx:thaapasa/linocut`.
- [x] Linocut works on Python 3.12 and later, from any folder. Rendering and tracing need no other
      programs.
- [x] `linocut --version` prints the version. `--help` works for `linocut` and for every command.

## Agent skill

- [x] The repository has an Agent Skill in `skills/linocut` that tells a coding agent when to use
      Linocut, how to choose between `redraw` and `trace`, and how to check and improve a result.
- [x] User can install the skill with `npx skills add thaapasa/linocut`.

## SVGO

- [x] Linocut minifies with the `svgo` command from `PATH`. SVGO 3 and 4 both keep the `viewBox`.
- [x] If `svgo` is missing or fails, `redraw` and `trace` still write the SVG and succeed. A note on
      stderr says that the SVG is not minified, and gives the reason or how to install SVGO.
- [x] An SVGO config in the current folder doesn't change the result.

## Files and errors

- [x] Commands create the missing folders of their output files.
- [x] An output file must have the right extension: `.json`, `.svg` or `.png`. This protects other
      files from a mix-up in the arguments.
- [x] An error that the user can fix, such as a missing file, an image that can't be read or bad
      JSON, prints one line to stderr. The command exits with a code other than 0 and shows no
      traceback.
