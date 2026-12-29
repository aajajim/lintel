# 0023: The spec is checked against the plans and the tests

Date: 2026-12-29
Status: accepted

## Context

Everything in Lintel hangs on criterion identifiers, yet only an agent
reading documents verified that they matched. A plan could cite a criterion
that was never written, a renamed test left its `Proved by:` line behind,
and a criterion could sit in no slice and never be built. The workflows
listed these as exit checks for the agent to confirm about its own work.

## Decision

- The core ships `spec_check.py`, part of `check`. It compares identifiers
  across the spec, the business rules, the changes, the plans and the test
  files, and fails when they disagree.
- It judges what is approved. Work in progress can be committed; `spec`,
  `plan` and `adopt` run it with `--drafts` before asking for approval.
- A plan that is done is history and is not judged.
- The exit checks it replaces are removed from the workflows.
- It imports its reading of documents from `status.py`, so that the status
  page and the check cannot read the same line differently. It is the first
  tool that needs another one beside it; the installer always brings both.

## Alternatives considered

- Asking a model whether two criteria contradict each other in words: useful,
  but it costs money, gives a different answer each time and cannot hold a
  commit back. `spec` and `review` keep that part.
- Failing when an approved criterion has no `Proved by:` line: every
  criterion not built yet would fail. The status page shows them instead.

## Consequences

- A project that updates may see failures that were there before. Each names
  the document and the line.
- Documents must keep the forms the templates give, as the status page
  already asked.
