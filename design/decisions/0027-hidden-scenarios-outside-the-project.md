# 0027: Hidden scenarios live beside the project

Date: 2026-12-29
Status: accepted

## Context

The agent that writes the code also writes, or at least reads, every test
it must pass. Code can be fitted to tests without doing what the spec says.
An independent check needs a writer that has not seen the code, and a place
the builder cannot read.

## Decision

- A `scenario-writer` agent works from a copy of the approved spec, the
  domain documents and the contracts, in a confined session where the
  project is hidden. It uses only the interface these documents state, and
  lists what it could not test without guessing.
- Scenarios live in `<project>-scenarios` beside the project, meant to be a
  repository of its own. `LINTEL_SCENARIOS` or `--from` moves it; nothing
  else knows the place.
- `scenarios.py` runs them from a person's shell or CI, before the review,
  and prints only which criteria pass. `--detail` is for the person who
  judges a failure.
- They are optional, offered when the spec is approved.

## Alternatives considered

- A folder in the project that the settings forbid to read: a shell command
  reads it, as record 0026 found.
- A branch of the same repository: `git show` reads it.
- Letting the confined session run the script outside its sandbox: the
  project's code, written by the agent, would run there too.
- Telling the builder why a scenario failed: the scenario would soon be
  known, one failure at a time.

## Consequences

- A person or CI must run them; `run` waits for the result.
- A scenario can be wrong. When code and scenario both agree with the spec,
  a person decides and the spec is corrected.
- CI needs read access to the second repository.
