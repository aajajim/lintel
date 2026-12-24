---
name: tidy
description: Sweep the codebase for what no single review sees (duplication, dead code, stale documents, rules not yet enforced) and plan small fixes that change no behaviour. Use every few plans or on a schedule, between plans, never during one.
---

# Tidy

Goal: the codebase stays as easy to enter as it was at the skeleton. Code
written fast accumulates near-copies, leftovers and documents that no
longer match; each is cheap to fix early and expensive later.

Survey first, read-only. Fix nothing in the survey.

## Steps

1. Confirm the working tree is clean and the check command passes.
2. Survey, using the tools the installed profiles name where they exist:
   - the same logic in two places, and helpers written again beside a
     shared one;
   - code nothing calls, exports nothing imports, dependencies nothing
     uses, commented-out code;
   - `docs/architecture.md` and `README.md` against the code, beyond what
     `docs_check.py` verifies: a block or a flow that changed meaning;
   - invariants in `docs/domain/invariants.md` still marked
     `not yet enforced`, and checks still running in a mode that accepts
     old violations;
   - rows in `docs/lessons.md` whose action is not done;
   - files that have grown past what one screen of the architecture page
     can explain.
3. Write the findings in `docs/changes/NNN-tidy-<date>.md`, ranked by the
   risk each carries for upcoming work, with `Kind: tidy`.
4. Propose fixes as plans of at most five tasks each. A fix changes no
   behaviour: where the code has no test, the first task is a
   characterisation test. Each plan goes through `run` and `review` like
   any other.
5. Ask the person which to do now and which to leave.

## Rules

- No new feature and no change of behaviour. Either is a change document
  of its own.
- One kind of fix per plan. A plan that removes duplication does not also
  rename. A rename or a move across many files is a mechanical plan: no
  size limit, the tool or rule named, existing tests untouched.

## Exit check

- The findings document exists and is ranked.
- Each proposed plan is within the size limit and changes no behaviour.

## Then

Stop. The plans are built through the normal loop.
