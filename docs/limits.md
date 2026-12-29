# Limits

What Lintel does not do, or has not proved.

- Tested on small projects only so far. It has not been proven on a large
  codebase, with a large team, or on a long-running production system.
- The tool settings were written from the documentation of Claude Code and
  Kilo Code as of December 2026. The repository's tests check what the
  installer writes, not how each tool behaves with it; `/skeleton` proves
  each rule in the project. Kilo Code gets no stop hook and no rule
  against a commit that skips hooks.
- Permission rules match a tool's own calls. A shell command can still
  write a protected path unless the tool's sandbox is on; `check.py`
  catches an edit to `.lintel/` at the next check.
- `test_guard.py` counts assertions and looks for markers; a test rewritten
  with fewer, stronger assertions needs a declared row. It does not judge
  whether an assertion is meaningful; mutation testing and review do.
- The plan limit (10 tasks, 600 lines of logic) is a default for one
  reviewer, not a measured optimum. `change_size.py` recognises comments
  by their usual markers and Python docstrings exactly; a comment inside
  an unusual construct may be counted as logic.
- Documentation checks verify that each parameter, return value, error
  and attribute is described, not that the description is right or
  useful. Examples and comments on critical passages rest on review.
- `/measure` depends on figures a person brings; Lintel connects to no
  monitoring or analytics tool.
- The evaluation has two `/build` tasks and one each for `/review`, `/plan`
  and `/spec`, all in one language. Its first comparison with a real model found the `build`
  instructions kept documentation complete at about half as much again in
  cost, with no measurable gain in correctness; the task was too easy to
  show one ([results](../evals/results/2026-12-29-build-instructions.md)).
- Stack profiles describe conventions, structure and required checks. Ready-made
  configuration exists for one combination, the starter
  `python-fastapi-postgresql`; for any other, the skeleton stage creates it
  and proves each rule by breaking it once.
- The starter's deployment and rollback are proved on a CI machine. The step
  over SSH was tried once against a server on the same machine, not yet from
  GitHub Actions to a real staging machine.
- One back-end profile and two tool adapters so far.
- `spec_check.py` compares identifiers and names. Two criteria that
  contradict each other in words still need a reader.
- `docs_check.py` verifies links, paths and the architecture Map, not
  meaning. The status page reads documents in the forms the templates
  give; anything else is shown with less detail, not with an error.
- `/run` needs a tool whose main session can start agents.
- The acceptance test book keeps answers in the tester's browser until
  they export. Results travel as files, not through a server.
