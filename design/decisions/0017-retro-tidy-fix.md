# 0017: Three workflows close the loop: retro, tidy, fix

Date: 2026-12-24
Status: accepted

## Context

Nothing in Lintel turned a repeated correction into a rule, swept for
accumulated duplication and drift, or gave a defect its own route. Teams
running agents at scale report spending a fifth of their week cleaning up
until they encoded corrections as rules and ran small periodic clean-up
changes. The Quick track said "build only", which does not ask for a
reproduction or a failing test.

## Decision

- `retro`, after every plan, incident or failed acceptance round, records
  problems in `docs/lessons.md`. A problem seen twice gets an action, in
  order of preference: a check, a project note, a proposal for a profile.
  Notes replaced by a check are pruned.
- `tidy`, every few plans, surveys read-only and proposes plans of at
  most five tasks that change no behaviour.
- `fix`, on the Quick track: reproduce, failing test tied to the
  criterion, cause, record how it escaped.
- `run` does the retro before reporting. `status.py` shows lessons with an
  action not done.

## Alternatives considered

- Background agents opening clean-up changes unasked: needs a scheduler
  and unattended merges; `tidy` is the same work started by a person.
- Legislate from a single occurrence: grows the agent file with rules
  that context-file research finds costly. Twice is the threshold.

## Consequences

- Eighteen core workflows instead of fifteen. Each new one is short and
  replaces something that was done ad hoc or not at all.
