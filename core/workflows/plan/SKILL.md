---
name: plan
description: Turn one slice of the spec, or one change, into a short reviewed plan made of small tasks that each have a verification command. Use before building anything that touches several files.
---

# Plan

Goal: `docs/plans/NNN-name.md`, short enough to review in five minutes and
precise enough that a fresh session can execute it task by task.

Change no code in this workflow. Read and search only.

## Steps

1. Identify the work: a slice from the spec (`docs/spec.md`, or
   `docs/spec/` for a spec split by area), or a change in `docs/changes/`.
   List the acceptance criteria it must satisfy, by identifier. A criterion
   marked `Proved by: none` whose behaviour the work changes gets a
   characterisation test as the first task.
2. Explore the code that the work touches. Find what already exists that can
   be reused: components, services, helpers, tests. If the tool supports a
   separate read-only agent for wide searches, use it and keep only its
   conclusions.
3. Read the decision records, the integration contracts and the profile
   documents that concern the area.
4. Write the plan from the template:
   - the approach in a few sentences, and the alternative that was rejected;
   - the interfaces: each type, function or method signature, endpoint
     and module boundary the work adds or changes, written out. This is
     the design the approver reads; keep it exact and short;
   - the files to create or change;
   - tasks, each small enough to finish and verify in one sitting, each with
     the criteria it covers and the exact command or observation that proves
     it done;
   - the size: number of tasks, and your estimate of changed lines of
     logic (tests, documents, comments and docstrings do not count). Over
     the limit in the standing rules of `.lintel/lifecycle.md` (or the
     project's own in `AGENTS.md`), split the work into several plans,
     each ending in something that runs. A rename, a move or another
     mechanical change the work needs goes in a plan of its own, first:
     it has no size limit, changes no behaviour, and names the tool or
     the single rule that produces it;
   - the `Test book:` line: the folder of the page on which the person will
     try the result before the merge, or `none` with the reason;
   - for a task with a screen, its file in `docs/screens/` if there is one;
   - the paths marked `Human reads` in `docs/architecture.md` that the
     work will touch;
   - what is out of scope.
   A task on an entity listed in the spec's `Data patterns` table names
   the pattern and follows its profile.
   Mark a task `[parallel]` only if it shares no file, no migration and no
   shared component with any other unfinished task. When unsure, leave it
   unmarked.
5. Hold each criterion of the work against every business rule, invariant
   and decision record, and against the older criteria on the same subject.
   Where doing what it says would break one, even for a good reason, say
   which two disagree under `Needs agreement`; do not choose silently.
   Flag there too: schema changes, new dependencies, changes to shared
   components.
6. Apply the `At plan` section of every profile in
   `.lintel/profiles/`.
7. Show the plan and ask for approval or corrections.

## Exit check

- `python .lintel/tools/spec_check.py --drafts` passes: every criterion
  the plan claims exists and is covered by a task.
- Every task has a verification that can be run or observed.
- The plan names existing code it reuses, or states that none applies.
- Items needing agreement are listed and answered.
- The user has approved the plan.

## Then

Stop. Tell the user to start a fresh session and either run the `run`
workflow, which builds every task in turn, or the `build` workflow on task 1
to go one task at a time by hand.
