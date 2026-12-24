# AGENTS.md

Keep this file under 100 lines. Add a line only for something an agent got
wrong twice or cannot learn from the code.

## Read first, every session

- `docs/domain/invariants.md`: what must never be broken.
- `docs/domain/glossary.md`: the words to use.

## Commands

<!-- Filled in by the skeleton workflow. The check command includes
     `python .lintel/tools/check.py`, which fails if a file the framework
     owns is missing or was edited by hand. -->
- Check, no network needed (before each commit): `TODO`
- Check, full (what CI runs): `TODO`
- Run the tests: `TODO`
- See where the project stands: `python .lintel/tools/status.py --text`
  (without `--text` it writes `status.html`)
- Run the app locally: `TODO`

## Where things are

- `README.md`: from a fresh clone to a running, checked application.
- `docs/architecture.md`: the whole system on one page, with diagrams and
  a map of the folders. Read it before a task that touches the structure.
- `docs/brief.md`: why this exists and for whom.
- `docs/domain/`: glossary, business rules (`BR-n`), invariants, actors.
- `docs/spec.md`, or `docs/spec/` for a spec split by area with its index
  in `docs/spec/README.md`: what it must do. Acceptance criteria are
  numbered `AC-n`, or `AC-<AREA>-n` by area; a `Proved by:` line names the
  tests that prove one.
- `docs/integrations/`: one contract per external system.
- `docs/decisions/`: why things are the way they are. Read the relevant
  record before changing an established choice.
- `docs/changes/`: one document per extension or amendment.
- `docs/plans/`: one plan per piece of work, with its progress notes.
- `.lintel/`: the framework's own files (lifecycle, installed profiles
  with their conventions and checks, scripts, manifest). Read them; never
  edit them. Everything in `docs/` is this project's.

## Rules

- Run the check command before saying work is done, and show its output.
- Do not edit tests or CI configuration to make a failing check pass.
- Ask before adding a dependency or changing the database schema.
- Never commit secrets or credentials.
- Record a decision in `docs/decisions/` when choosing between real
  alternatives.
- Document the code you write, and update `README.md` and
  `docs/architecture.md` in the same commit as a change that affects them.

## Project-specific notes

<!-- Things that have surprised an agent in this codebase. -->
