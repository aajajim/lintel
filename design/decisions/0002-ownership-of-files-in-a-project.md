# 0002: The framework's files live under .lintel, the project owns docs

Date: 2026-12-05
Status: accepted (replaces the earlier layout, where framework documents
were placed under the project's documents folder)

## Context

In a project, the framework's documents sat among the project's own
(brief, spec, decisions, plans), which made it unclear what could be edited
and what an update would replace.

## Decision

Everything the framework owns in a project is under `.lintel/`, plus the
workflows and agents in the folders the coding tools read, whose location
the tools impose. `docs/` holds only the project's documents. The manifest
lists every owned file. The installer replaces owned files, never
overwrites or deletes the project's, and has a `--check` mode for CI.
Owned files are committed with the project.

## Alternatives considered

- Not committing the framework's files and regenerating them: an agent or a
  CI job would need the framework at hand, and the version used would not
  be pinned.
- A git submodule: heavier for users, and the tools still need the files
  copied into their own folders.

## Consequences

- A project carries a copy of the framework's files and must run the
  installer to update.
- Files a profile creates as starting points in `docs/` become the
  project's and are not updated afterwards.
