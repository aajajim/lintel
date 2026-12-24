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
- A person approves every merge to the main branch.
- No secret in the repository; a secret scan runs before commit and in CI.
- Decisions between real alternatives are recorded.
- Documentation in the code: every module, and every public class and
  function, states its purpose. Each stack profile's documentation linter
  fails the check when one is missing.
- `README.md` and `docs/architecture.md` are part of the change that
  affects them; `python .lintel/tools/docs_check.py` runs in `check`.

## At skeleton

Wire every `standard` check of every selected stack profile into `check`,
or into `check --full` if the profile marks it `Needs network: yes`.

## At ship

A person triggers the production deployment through the pipeline.
