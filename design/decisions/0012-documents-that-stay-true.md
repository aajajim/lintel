# 0012: Code documentation, the README and an architecture page are part of the change

Date: 2026-12-24
Status: accepted

## Context

On a project built with Lintel, three things were found wanting. The
generated code carried little documentation: docstrings were required
only under `rigor/regulated`. The project's README was written at the
skeleton and then left behind as commands and settings changed; nothing
in the daily loop looked at it again. And nothing showed the whole system
to a person new to the code: decisions explain why, the spec says what,
but neither says where things are or how the parts fit.

## Decision

- Documentation in the code is required from `rigor/standard`: the
  purpose of every module and of every public class and function, checked
  by each language profile's linter. `regulated` keeps the fuller form.
- Every project has `docs/architecture.md`, created from a template with
  fixed sections: one paragraph, context, building blocks, a Map of the
  folders, main entities, main flows, where to start reading, decisions.
  Diagrams are Mermaid blocks in the Markdown.
- `skeleton` (or `adopt`) writes the README and the architecture page.
  `build` updates code documentation, the README and the page in the same
  commit as the change that affects them. `review` has a Documentation
  category. `ship` follows the README from a clean checkout.
- The core ships `docs_check.py`, wired into `check`: dead links and
  paths in both documents, a README that does not point to the page, a
  page still the template or without a diagram, a Map path that does not
  exist, and a tracked folder beside mapped ones that is not in the Map.

## Alternatives considered

- Generate the architecture diagrams from the code: always current, but
  stack-specific, and a generated import graph shows what exists, not
  what a newcomer needs to see first. The Map check gives the part of
  "always current" that matters most: a new folder cannot go unlisted.
- A documentation site or a diagram tool with its own files: a second
  toolchain and binary or generated files in review. Mermaid is text,
  diffs like code and is drawn by the common hosts.
- A periodic "refresh the docs" workflow: documents are then wrong
  between two refreshes, and the refresh has no test to pass.
- Check the README by running its commands: needs to parse free text into
  commands, and would run them on every commit. `ship` does it once per
  release, with a person's judgement, from a clean checkout.
- Leave code documentation to `regulated`: the cost of a one-line purpose
  is small when written with the code, and the missing ones are what
  makes generated code hard to enter.

## Consequences

- `docs_check.py` verifies existence, not meaning. A README that
  describes a command wrongly passes; review and ship cover that.
- The Map rule produces a failing check when a folder is added without a
  row. That is intended, and costs one line in the same commit.
- Where a host does not draw Mermaid, diagrams show as code blocks; the
  Map and the text still read.
- A project updated from an earlier version gets the page as a template
  and new linter findings on existing code: gaps to plan, with a ratchet
  where the code base is large.
