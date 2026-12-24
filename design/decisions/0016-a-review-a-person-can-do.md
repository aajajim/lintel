# 0016: Plans are sized for review, and review leaves a record

Date: 2026-12-24
Status: accepted

## Context

Delivery research in 2025 and 2026 found review to be where the gains of
generated code are lost: larger changes, longer review. Practitioners who
removed human reading reported outages. Lintel had a person approve every
merge but nothing limited what that person was handed, nothing said which
code they must read themselves, and the review's output was a chat
message. One plan in the first real project had 29 tasks.

## Decision

- A standing rule caps a plan at 10 tasks and about 600 changed lines
  outside tests and generated files; a project may set its own figures.
- The plan template gains `Interfaces` (types, signatures, boundaries) and
  a `Size` line: the design is approved before the code exists.
- The architecture Map gains a `Human reads` column for paths a person
  reads line by line.
- `review` ends with a record in `docs/reviews/`, from an installed
  template: size, files to read, criteria with tests, checks run with
  results, findings, what was not verified, verdict. `run` saves it;
  `ship` requires it; `status.py` reads it.

## Alternatives considered

- No limit, rely on the reviewer agent: it does not tire, the person does.
- A hard check on diff size: the right figure depends on the project, and
  generated files distort it. The reviewer reports it as a finding.
- Agent-to-agent review with optional human review: its own authors call
  it irresponsible at low throughput.

## Consequences

- More, smaller plans, each with its own approval. That is the intent.
- The figures 10 and 600 are defaults chosen for a single reviewer, not
  measured values.

## Amended 2026-12-24 (0.11.1)

The limit as first written counted every changed line outside tests. That
penalised two things the framework wants: documenting code, and mechanical
refactoring. The limit now counts lines of logic only (`change_size.py`
sets aside tests, documents, generated files, blank lines, comments and
docstrings), and a mechanical change gets a plan of its own with no limit,
reviewed for one property: no behaviour changed.
