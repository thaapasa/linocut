# Linocut

A command-line tool that turns images into clean, layered SVGs. [README.md](README.md) tells what it
does and how to use it, and [ARCHITECTURE.md](ARCHITECTURE.md) how a redraw works.

## Commands

`mise install` sets up the tools and the Python packages.

- `mise run lint`
- `mise run format`: formats the code with Ruff, and Markdown and config files with oxfmt.
- `mise run format:check`
- `mise run test`: to run one test, use `uv run pytest -k <name>`.
- `mise run build`
- `uv run linocut`: runs the command from the source.

The CI workflow runs the same checks. Run them before you commit.

## Layout

- `src/linocut/`: the package. `cli.py` has the arguments of every command.
- `tests/`: pytest tests. They draw their images in code, so don't add image files.
- `specs/`: the requirements.
- `skills/linocut/`: the skill that teaches agents to use Linocut. When you change a command or the
  workflow in the README, update it too.
- `design/`: the Brilliant project with the sources of the icon and the social preview images.
- `assets/`: the exported icon and social preview images. See `assets/README.md`.

## Rules

- Ask the user before you change the config format, a default or the classes of the paths.
  `specs/redraw.md` promises that configs keep giving the same drawing.
- If `tests/test_same_drawing.py` fails, find out why before you change its expected numbers.
- The settings of a redraw are documented in `REFERENCE` in `src/linocut/config.py`, which
  `linocut redraw --help` shows. Update it with the code, and don't repeat the list in other docs.
- For a problem that the user can fix, raise `LinocutError` with a message on one line that names
  the file or the setting.
- Ruff and pytest are `uv` dev dependencies. Every other tool goes in `mise.toml`.

## Design

The icon and the social preview images are drawn in a Brilliant project. Structure:
`design/Linocut/README.md`. Code reviews skip `design/`.

## Specs

Requirements live in `specs/`, one file per app area. Format: `specs/README.md`.

- Read the relevant spec before planning or implementing a feature.
- Add new requirements as `- [ ]`. Tick them (`- [x]`) in the commit that implements them.
- Ask before changing or removing a requirement, and before implementing anything that depends on an
  "Open questions" item.
- Don't build "Not required" items or raise them in reviews.
- "Free choices", and any detail that the specs don't name, are yours to decide. If changing one
  gives the current task a better result, such as in design, architecture, or UX, change it without
  asking.
- Format specs after editing with oxfmt: `mise run format`.
