# 0014: Tests are measured, not trusted

Date: 2026-12-24
Status: accepted

## Context

Studies of agent-written tests in 2026 found high coverage with weak
assertions, files fully covered whose tests detect no change, and mocks
aimed at the project's own logic. An evaluation of testing instructions
found that telling an agent to write tests first did not raise correctness
and could anchor it on its own weak test. Lintel required a test first,
named after its criterion, and a reviewer's judgement; nothing measured
whether a test could fail, and nothing detected a weakened test.

## Decision

- `core/tools/test_guard.py`, part of `check`: a deleted test, an added
  skip marker or a net loss of assertions fails unless declared in
  `docs/test-changes.md` in the same change.
- Each language profile names a mutation tool. The reviewer runs it on
  changed files under `standard`; under `regulated` a score below the
  project's threshold fails `check`.
- `build` keeps test-first but says what the test must be: an assertion on
  what the behaviour produces, a failure-path test, no mock of the
  project's own domain code.
- Property-based tests are asked for only where a property is already
  written: a domain invariant.

## Alternatives considered

- Drop test-first: the evaluation is one task and its differences were
  within noise; the criterion-named test is also what makes changes
  traceable. Measuring is the better response than removing.
- A separate agent writes acceptance tests before the builder: sound, and
  the next step if mutation scores stay low; more machinery than the
  evidence yet justifies.
- Mutation as a blocking check for everyone: slow and noisy on code that
  did not start with it; `standard` reports, `regulated` blocks.
- Require a testing technique by instruction: the evidence is that naming
  a technique does not make agents use it well.

## Consequences

- The assertion count is a proxy; a rewritten test with fewer, stronger
  assertions needs a declaration. That costs one row.
- Mutation thresholds are a project decision made at the skeleton.
