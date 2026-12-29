# 0020: Production results come back as proposed changes

Date: 2026-12-29
Status: accepted

## Context

`frame` asks for a success measure that can be observed, and nothing read
it again. `ship` verifies that a release runs, not that it did what the
brief said it would. The last stage, Evolve, waited for somebody to have
an idea. A project could finish every plan and never learn that its target
was missed.

## Decision

- A core workflow, `measure`, compares production results with the brief's
  success measure and gives each gap a follow-up. It belongs to Evolve;
  the lifecycle keeps its eight stages.
- `ship` opens a record in `docs/outcomes/` with the date the results are
  to be read. The record is the reminder: `status.py` lists it under
  `Waiting for you` from that date, and lists a gap left without a
  follow-up.
- The brief's success measure becomes a table: today's value, target,
  where it is read, how long after a release. A brief written as prose
  still works; a measure with no target gets the verdict `not readable`.
- A person brings the figures and confirms the readings. The agent holds
  no production credential, records totals only and never estimates.
- A gap becomes a draft in `docs/changes/`, and takes the path any change
  takes: approval, then `plan` for an extension or `amend` for a change
  of direction. A criterion that does not hold in production is a defect,
  for `fix`. A person may accept a gap, by name.

## Alternatives considered

- Extend `ship`: results are read days or weeks after the release, in
  another session, and a release should not stay open until then.
- Extend `retro`: it asks how the work went, not whether the product
  worked, and it runs before the release.
- An agent that queries monitoring or analytics on a schedule: needs
  production access and a scheduler, against `Agents are constrained`,
  and an adapter per tool. A project can export a report for `measure` to
  read; a profile can say how under `At measure`.
- A script that compares figures with targets: measures are written in
  words and units of all kinds, and the comparison is the easy part. The
  script part is kept to what is mechanical: due, unconfirmed, unanswered.

## Consequences

- Nineteen core workflows instead of eighteen, and a fourth and fifth
  point where a person is needed, after the release only: confirming the
  readings and approving a proposed change.
- The result is as good as the figures a person brings.
- A project already running has no record until its next `ship`, or until
  a person starts `measure`.
- With several measures read at different dates, the record is due at the
  earliest; the later ones are marked `too early` and get a new record.
