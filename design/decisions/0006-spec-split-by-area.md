# 0006: A large spec is a folder split by area, with area-prefixed criteria

Date: 2026-12-09
Status: accepted

## Context

One `docs/spec.md` works for a small product. For a large one, or for an
existing codebase retro-specified by `adopt`, the file grows to thousands
of lines: agents read far more than the task needs, parallel work on
different areas collides in one file, and a single `AC-n` sequence gives no
hint of where a criterion lives. A spec written from an existing codebase
also describes behaviour that was built long ago, and nothing records which
tests, if any, pin that behaviour down.

## Decision

- A project keeps either `docs/spec.md` (the default) or `docs/spec/`: one
  file per functional area and an index, `docs/spec/README.md`, that lists
  each area, its file and its criterion prefix, and holds what all areas
  share (roles, the `Data patterns` table, security, quality, boundaries,
  slices, non-goals). Rule of thumb for splitting: one file would pass
  about 500 lines, or the product has clearly separate functional areas.
- Criteria are `AC-n` in a single spec and `AC-<AREA>-n` in a split one,
  AREA being 2 to 8 capital letters declared in the index. The standing
  rule is extended: identifiers are never renumbered or reused, a prefix is
  never changed or reassigned, and a spec split later keeps its `AC-n`
  identifiers.
- A criterion may carry a `Proved by:` line naming its tests. It is
  mandatory in a retro-spec written by `adopt`, with `none` where no test
  exists, and such a criterion gets a characterisation test before its
  area is changed. The regulated profile makes the line mandatory for every
  built criterion.
- The index and area templates are not created by default. They live in
  `core/templates/on-demand/`, are installed as framework files under
  `.lintel/templates/`, and the `spec` workflow copies them when the
  project chooses the folder form. A template `<name>.md` is not created by
  the installer where the project keeps a folder `<name>/`, so a project
  that deleted `docs/spec.md` after splitting does not get it back.
- Workflows name the spec as "the spec (`docs/spec.md`, or `docs/spec/`
  for a spec split by area)" where they need a path; a test rejects a core
  or profile file that names `docs/spec.md` without the folder nearby.

## Alternatives considered

- A profile for large projects that swaps the spec form: the form is a
  property of one project's documents, not a stack, rigor or delivery
  choice, and every workflow that reads the spec would need a hook to find
  it. One sentence in each workflow is simpler.
- Always a folder, even for a small project: more files and an index for a
  spec that fits on a few screens.
- Global `AC-n` numbering across area files: no collision risk, but the
  identifier no longer says where the criterion lives, and two people
  adding criteria to different areas race for the next number.
- Creating the folder templates in `docs/` at installation: every small
  project would carry two unused files and two competing spec forms.
- A `Proved by:` line required everywhere: it duplicates what the
  identifier in the test name already gives in a project built with the
  framework from the start; it pays off where tests predate the spec.

## Consequences

- Tools and readers that look for criteria must accept both identifier
  forms; a spec that was split keeps old `AC-n` identifiers next to new
  `AC-<AREA>-n` ones.
- Prefix uniqueness and `Proved by:` lines pointing to real tests are
  checked by review, not yet by a script. A spec linter would be the next
  step if review misses them in practice.
- Not yet proven on a large codebase.
