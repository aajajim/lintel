---
name: retro
description: Record what went wrong during a plan, an incident or an acceptance round, and turn each problem seen twice into a check, a project note or a proposal for a profile. Use at the end of every plan, after a production defect, and after a failed acceptance round.
---

# Retro

Goal: a correction is made once. What an agent or a person had to fix by
hand twice becomes something that is enforced or stated, and the list of
lessons stays short enough to be read.

Change no application code here.

## Steps

1. Gather facts, not impressions:
   - the plan's Progress notes: tasks retried, failed or blocked;
   - the records in `docs/reviews/` for the plan: every finding;
   - rows added to `docs/test-changes.md`;
   - with staged delivery, the failures in the release's acceptance
     summary and any hotfix;
   - what the person corrected by hand or had to say twice.
2. Add one row per problem to `docs/lessons.md`: the date, where it came
   from, what happened in one line, and whether the same kind of problem
   is already in the file.
3. A problem seen for the second time gets an action, the first that fits:
   - **a check**: a lint rule, a test, a rule in the project's check
     command, with an error message that says how to fix it;
   - **a note** in `AGENTS.md` under `Project-specific notes`, one line,
     only for what no check can express;
   - **a proposal** for a profile or for the framework, written in the
     row, for the person to carry upstream.
   A problem seen once gets `none yet`. Do not legislate from one case.
4. An action that is a check becomes a task in the next plan, or a small
   plan of its own, and is proved by breaking it once.
5. Prune: when a check now enforces what a note in `AGENTS.md` said, remove
   the note. Mark the row done.

## Exit check

- Every finding ranked blocking or should fix, and every retried or failed
  task, has a row.
- Every problem seen twice has an action and an owner: a task, a note
  written, or a proposal.
- `AGENTS.md` is still under its line limit.

## Then

Stop. Report the rows added and the actions decided.
