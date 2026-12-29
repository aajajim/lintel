# 0035: A ticket is triaged like an alert, once a person labelled it

Date: 2026-12-29
Status: accepted

## Context

Requests arrive as issues, and anyone may be able to open one. Alerts already
have a queue, a record and a workflow that ends in one proposal.

## Decision

- `triage` takes tickets too, recorded as `ticket/<number>`. It ends in a draft
  change, a fix, or the reason why nothing is needed.
- A ticket is taken only when a person put a label on it or names it. The
  label asks for a look; it approves nothing.
- In the starter, `tickets.py` lists the queue and refuses to print an issue
  without the label.
- Nothing starts `triage` by itself.

## Alternatives considered

- A workflow of its own: the same steps twice.
- Copying each labelled issue into a draft by a script: a stranger's text would
  sit in the project's documents, where agents read it as the project's.
- An agent started by the label: it needs an account and a budget.

## Consequences

- One queue, one record, one place to look for what waits.
- `docs/alerts/` now holds more than alerts. Renaming it would break projects.
