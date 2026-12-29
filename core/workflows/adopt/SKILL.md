---
name: adopt
description: Bring an existing codebase under the framework without rewriting it: survey it, record how it really works, establish a baseline check, and agree an ordered list of gaps. Use once on a project that was not started with this framework.
---

# Adopt

Goal: an existing project gains the framework's memory and checks, starting
from how it actually is. Nothing is refactored in this workflow.

Describe what exists; do not describe what should exist.

## Steps

1. Survey, read-only: the structure, the languages and frameworks, how it
   is run, tested, built and deployed, the dependencies, and any existing
   documentation or CI. Use a separate read-only agent for wide searches if
   the tool supports one.
2. Run what already exists: tests, linters, the build. Record the baseline
   exactly, including what fails. Fix nothing.
3. Write `AGENTS.md` with the real commands and a map of where things are.
4. Fill in `docs/architecture.md` from its template with the structure as
   it is: context, building blocks, the Map of folders, main entities and
   main flows. Write `docs/decisions/0001-current-architecture.md` for
   the rules the code really follows. Where the code
   is inconsistent, say so. Compare with the installed profiles in
   `.lintel/profiles/` and list each difference as a gap, not as
   something to fix now.
5. Write `docs/domain/` from the code, the screens and the user: the terms
   actually used, the rules actually enforced. Mark each as observed or
   told by the user.
6. Write the spec as observed behaviour, a retro-spec: the main flows in
   `docs/spec.md`, or, for a large codebase, one area at a time in
   `docs/spec/` (see the `spec` workflow for the split form). Write each
   observed behaviour as a criterion and map it to the existing tests that
   prove it, on a `Proved by:` line; write `Proved by: none` where no test
   does. Mark each criterion as observed from code, observed by running, or
   told by the user. Do not invent intent.
7. Interview the user for the decisions the code cannot explain: why this
   database, why this structure, what must never change. Record each with
   the `decide` workflow.
8. List the gaps against the framework's standard: missing check command,
   missing tests around critical flows, no type checking, no layer rules,
   no secret scan, no CI gate, no design system, and each check the installed
   profiles require. Rank them by the risk they
   carry for upcoming work.
9. Propose a ratchet. Each new check starts in a mode that accepts today's
   violations as a baseline and rejects new ones, so the check can be
   turned on now and the backlog reduced over time.
10. Create the single check command from what passes today, including
    `python .lintel/tools/check.py`, with its two levels (see `The check
    command` in `.lintel/lifecycle.md`): `check`, which needs no network,
    in a pre-commit hook, and `check --full` in CI.
    Add `status.html`, the page written by
    `python .lintel/tools/status.py`, to `.gitignore`. Put
    `python .lintel/tools/docs_check.py` in the check command once
    `README.md` and `docs/architecture.md` pass it; correcting the README
    is among the first gaps to close. `python .lintel/tools/test_guard.py`
    goes in from the start: it judges changes, not the existing tests.
    `python .lintel/tools/spec_check.py` goes in with the retro-spec.
    If the installer reported rules missing from an existing tool
    settings file, merge them from `.lintel/tool-settings/`.
11. Agree with the user the order in which gaps will be closed. Each gap
    becomes a change handled by the normal `plan`, `build`, `review` loop.

## Rule for later changes

Before changing an area, give each of its criteria marked
`Proved by: none` a characterisation test that pins down its current
behaviour, and name that test on the line. Then change it.

## Exit check

- The check command exists and passes on the code as it is today.
- `AGENTS.md` contains commands that were actually run.
- The baseline of failures is written down.
- `python .lintel/tools/spec_check.py --drafts` passes: every criterion
  of the retro-spec has a `Proved by:` line, and each test it names exists.
- The gap list is ranked and the user has agreed the order.
- No production code was changed.
