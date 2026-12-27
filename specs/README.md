# Specs

Requirements for Linocut, one file per area. Agents use these files for feature planning and
implementation.

Each file has a heading, a short description of the area and a list of requirements:

- `- [ ]` means planned.
- `- [x]` means implemented.

Keep requirements at the level of what a user or caller can do. Leave implementation details to the
code. When a requirement depends on another area, link to that area's file.

A file can have two sections that tell agents where not to spend effort. They go after the
requirements and before the technical notes:

- "Not required" lists what Linocut skips on purpose: features it doesn't have, failures it doesn't
  guard against and attacks it doesn't defend against. Agents don't build these, and reviews don't
  raise them. Each item gives the reason, and the change that would make it matter, if one is known.
- "Free choices" lists examples of details that agents decide on their own.

Any detail that the specs don't name is a free choice too. The current code is not a promise. When
changing a free choice gives the current task a better result, such as in design, architecture, or
user experience, an agent changes it without asking the user. If something must stay a certain way,
write it as a requirement.

A file can have a "Technical notes" section for plans about the code that a later feature needs,
such as a refactoring to do when that feature starts. The notes go after the requirements and before
the open questions.

A file can end with an "Open questions" section for decisions that are not made yet.

After editing a spec, format it with oxfmt: `mise run format`.

## Areas

- [Redraw](redraw.md): redrawing an image as an SVG with one path per color.
- [Trace](trace.md): tracing an image with VTracer.
- [Helper commands](helpers.md): `init`, `paths`, `minify` and `compare`.
- [CLI and packaging](cli.md): installation, the agent skill, errors, output files and SVGO.
