# Rigor: standard

The default quality base. Each stack profile lists its checks with a
`Required from` column and a `Needs network` column; under this profile,
every check marked `standard` is mandatory and those marked `regulated`
are optional.

## Conventions

- One check command, two levels: `check` runs everything that needs no
  network, before each commit; `check --full` adds the checks marked
  `Needs network: yes` and runs in CI.
- CI must be green, with `check --full`, before a merge.
- A person approves every merge to the main branch, unless the project
  turned on light approval (`.lintel/lifecycle.md`).
- No secret in the repository; a secret scan runs before commit and in CI.
- Decisions between real alternatives are recorded.
- Documentation in the code, so that a caller need not open a function:
  every module states its purpose; every public function its purpose,
  parameters, return value and errors raised; every public class and
  interface what it represents and its attributes. Each stack profile's
  documentation checks fail when one is missing. Examples and comments on
  critical passages are judged by the reviewer.
- `README.md` and `docs/architecture.md` are part of the change that
  affects them; `python .lintel/tools/docs_check.py` runs in `check`.
- The spec, the plans and the tests agree on their criteria:
  `python .lintel/tools/spec_check.py` runs in `check`.
- Tests are not weakened silently: `python .lintel/tools/test_guard.py`
  runs in `check`. The mutation tool of each language profile is run by
  the reviewer on the changed files; surviving mutants are findings, not
  yet a failing check.
- The rules Lintel wrote into each coding tool's settings stay there;
  `check.py` reports one that has gone. See `What is enforced, and by
  what` and `Agents are constrained` in `.lintel/lifecycle.md`.
- A plan stays within the review limit of the standing rules, and every
  plan ends with a record in `docs/reviews/` and a `retro`.

## At skeleton

Wire every `standard` check of every selected stack profile into `check`,
or into `check --full` if the profile marks it `Needs network: yes`.

## At ship

A person triggers the production deployment through the pipeline.
