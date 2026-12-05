# Rigor: standard

The default quality base. Each stack profile lists its checks with a
`Required from` column; under this profile, every check marked `standard`
is mandatory and those marked `regulated` are optional.

## Conventions

- One `check` command runs everything; the same command runs before commit
  and in CI.
- CI must be green before a merge.
- A person approves every merge to the main branch.
- No secret in the repository; a secret scan runs before commit and in CI.
- Decisions between real alternatives are recorded.

## At skeleton

Wire every `standard` check of every selected stack profile into `check`.

## At ship

A person triggers the production deployment through the pipeline.
