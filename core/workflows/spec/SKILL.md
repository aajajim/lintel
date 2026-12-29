---
name: spec
description: Turn an approved brief and domain into a testable specification by interviewing the user about flows, screens, data, rules and security. Use after domain and before any design or code.
---

# Spec

Goal: the spec (`docs/spec.md`, or `docs/spec/` for a spec split by area),
precise enough that a different agent in a fresh session could build from
it without asking what was meant.

Write no code in this workflow. Describe behaviour, not implementation.

## Steps

1. Read `docs/brief.md` and `docs/domain/`. If either is missing or not
   approved, stop and say so. Use the glossary's terms throughout, and cite
   business rules by their identifier instead of restating them.
2. Choose the form with the user (see `.lintel/lifecycle.md`): one file by
   default; split by area when one file would pass about 500 lines or the
   product has clearly separate functional areas. To split, copy
   `.lintel/templates/docs/spec/README.md` to `docs/spec/README.md` and
   `area.md` once per area, declare each area with its file and prefix in
   the index, and delete the unused `docs/spec.md`. A single spec that
   already has content is split the same way: its criteria keep their
   `AC-n` identifiers, and the split is recorded with the `decide`
   workflow.
3. Interview the user, one question at a time. Prefer concrete examples over
   general statements, and ask for a real sample whenever data or a file is
   mentioned. Cover each area until nothing is ambiguous:
   - **Users and roles.** Who can see and do what.
   - **Flows.** For each user goal, the steps from start to finish.
   - **Screens.** For each screen: what it shows, and its empty, loading and
     error states.
   - **Data.** Entities, where each comes from, volumes, how long it is kept.
   - **Files.** Formats accepted and produced, sizes, what happens to a bad
     file.
   - **Business rules.** Which rules from `docs/domain/rules.md` apply
     where. A rule that is missing there is added there first.
   - **External systems.** Each one the system exchanges data with, those
     under `Other systems` in `docs/setup.md` included. Each gets its own
     contract through the `integrate` workflow.
   - **Security.** Sensitivity of the data, authentication, audit needs.
   - **Quality.** Volumes, browsers, accessibility level.
   - **Service targets.** For anything that runs as a service: how much of
     the time it must answer, how many requests may fail, how fast it is.
     Ask what a miss would cost the users, and propose the loosest figure
     they can live with: a stricter one costs more to keep.
4. Write acceptance criteria. Number them `AC-1`, `AC-2` in a single spec,
   `AC-<AREA>-1` in a split one, and phrase each as
   `WHEN <condition> THE SYSTEM SHALL <behaviour>`. Each must be checkable by
   a test or by looking at a screen. A success measure of the brief that
   the system itself must record gets a criterion too. Where tests already exist, name them on
   a `Proved by:` line.
5. Write the boundaries: what the agent always does, what it asks first
   about, and what it never does.
6. Cut the work into vertical slices. Each slice delivers something a user
   can see end to end and lists the criteria it satisfies. Slice 1 is the
   thinnest possible path through the whole system.
7. List open questions that the user could not answer, each with the
   assumption that will be used until it is answered.
8. Decide the data patterns, entity by entity. Read
   `.lintel/catalogue.md`; where an entity's needs match the `use
   when` of a pattern, propose it for that entity with its cost and its
   `do not use when`, and let the user decide. Fill the `Data patterns`
   table: one row per entity and pattern, with the reason. Several patterns
   may apply in one project, each to different entities. A pattern that is
   not installed yet is added with the `reprofile` workflow.
9. Apply the `At spec` section of every profile in
   `.lintel/profiles/`.
10. Write the spec using the templates' headings (in a split spec, what all
   areas share goes in the index), then ask for approval.

## Exit check

- Every acceptance criterion is testable as written.
- Every screen lists its empty, loading and error states.
- `Service targets` has a figure in each row, or `None` with its reason.
- Every external system is listed and has, or is scheduled for, a contract.
- Every entity that uses a data pattern has a row in the `Data patterns`
  table, and every pattern named there is installed or scheduled.
- `python .lintel/tools/spec_check.py --drafts` passes: rules cited exist,
  criteria are unique, in a slice and under their area's prefix.
- Non-goals from the brief are repeated, and nothing in the spec contradicts
  them.
- The user has approved the spec.

## Then

Offer the user hidden scenarios, once the spec is approved: checks written
from it by an agent that sees neither plan nor code, started by the user
with `python .lintel/tools/confined.py start <tool> --scenarios`. If they
want them, add a line saying so to `AGENTS.md`.

Stop. For a new project, tell the user to start a fresh session and run the
`screens` workflow if the spec has screens, then the `integrate` workflow for
each external system, then the `skeleton` workflow. For an extension of an existing system, the spec change
goes in `docs/changes/NNN-name.md` and states which criteria it adds, changes
or removes.
