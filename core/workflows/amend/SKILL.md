---
name: amend
description: Change the brief or the spec of a project that already has built work, by analysing the impact first, getting approval, then updating brief, domain, spec, decisions and plans in order before any code changes. Use when the direction, scope or a requirement changes after building has started.
---

# Amend

Goal: a change of direction carried through every document it touches, with
its effect on built and planned work known and approved before anything is
modified.

Change no code in this workflow. Change no document before step 5.

## Steps

1. Make sure nothing is in flight. If a task is half done, run the `handoff`
   workflow first. The working tree must be clean.
2. Capture the amendment. Interview the user, one question at a time, until
   you can state what changes in the brief or spec, and why. Ask what
   triggered it: the reason often shows the change is larger or smaller
   than first described.
3. Analyse the impact, read-only. Trace the amendment through:
   - **Brief.** Which sections change. Does the success measure still hold?
   - **Domain.** Terms, business rules, invariants and actors that change.
     A changed invariant is the most expensive kind of amendment: say so.
   - **Spec.** For every acceptance criterion: unchanged, changed, removed,
     or new. Screens, data, files, rules and roles affected.
   - **Decisions and contracts.** Decision records that no longer hold,
     integration contracts that change, profiles to add or remove.
   - **Built work.** Find the code and tests behind each changed or removed
     criterion, using the criterion identifiers in tests, commit messages
     and `Proved by:` lines.
     Classify each piece: keep, rework, or remove.
   - **Data.** Existing data that must be migrated, and whether the
     migration can be reversed.
   - **Plans.** Tasks done that are now invalid, tasks in progress, tasks
     not started that change or disappear.
   Apply the `At amend` section of every profile in
   `.lintel/profiles/`. If a criterion cannot be traced to code,
   say so; do not guess.
4. Write the impact report as `docs/changes/NNN-name.md`, from the template,
   or in the draft the `measure` workflow left there for this amendment.
   Include the cost in plain terms (how much built work is reworked or
   thrown away) and at least two options, for example the full amendment,
   a reduced one, or deferring it, with a recommendation. Ask the user to
   choose. If the user drops the amendment, mark the report `rejected` and
   stop.
5. Apply the approved option to the documents, in this order:
   1. `docs/brief.md`: edit the sections, and add a dated line under
      Amendments naming the change document.
   2. `docs/domain/`: update terms, rules and invariants. A withdrawn rule
      stays in place, marked withdrawn.
   3. The spec (`docs/spec.md`, or `docs/spec/` for a spec split by
      area): update criteria without renumbering. A removed criterion
      stays in place marked `removed by change NNN`; a changed one is
      rewritten and marked `changed by change NNN`; new ones take the next
      free numbers, in their area for a split spec. A new area is declared
      in the index first. Update the slices.
      Then the drawings in `docs/screens/` it affects, with the `screens`
      workflow.
   4. Decision records: supersede with the `decide` workflow. Integration
      contracts: update the affected ones.
   5. `AGENTS.md`, only if commands change. A change of profile is made
      with the `reprofile` workflow, never by editing `.lintel/`.
6. Update the plans:
   - mark unfinished plans that the amendment touches as
     `needs replanning`, with the change number;
   - write one rework plan covering, in this order: removals, migrations,
     rework of existing features, then new work. Use the `plan` workflow's
     rules for tasks and checks.
   Removing the tests of a removed criterion is legitimate here, and only
   here: each such removal is a named task in the rework plan.
7. Show the user the updated documents and the rework plan, and ask for
   approval of the plan.

## Exit check

- The impact report classifies every acceptance criterion.
- Every changed or removed criterion is traced to built work, or stated as
  not traceable.
- Brief, domain, spec, decisions, contracts and plans agree with each other: no document still
  describes the old direction.
- No criterion was renumbered.
- The rework plan is approved, and no code was changed.

## Then

If the project has hidden scenarios and criteria changed, tell the user to
have them rewritten first:
`python .lintel/tools/confined.py start <tool> --scenarios`.

Stop. Tell the user to start a fresh session and run the `run` workflow on
the rework plan.
