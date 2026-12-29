---
name: try
description: Prepare a page on which a person tries what a plan built, step by step, and records what works and what does not; then sort their answers. Use once a plan is built and reviewed, before the merge, and again when the answers are back.
---

# Try

Goal: the person has tried what the plan built and said, scenario by
scenario, whether it works. Their answers decide, not the tests.

Never record an answer or an acceptance on someone's behalf.

## To prepare the page

1. Read the plan's `Test book:` line. If it says `none`, stop. If it names
   no folder, use `docs/trials/<plan number>-<name>/` and write it there.
2. Write `scenarios.json` in that folder from the spec, not from the code:
   - at least one scenario per criterion of the plan, refusals included; one
     that a person cannot see goes under `not_tried` with the reason;
   - in the glossary's words, at most eight steps a person can follow
     literally, with the values to type, and a result visible on screen.
   Fields: `release` (`<project>-plan-<number>`), `title`, `language` (`en`
   or `fr`), `environment` (where it runs), `url`, `instructions` (how to
   start it, how to sign in, and to put the exported file in this folder's
   `results/`), optional `not_tried` (criterion to reason), and
   `scenarios`, each with `id` (`S-01`), `title`, `criteria`, `role`,
   `preconditions`, `steps`, `expected`.
3. Start the application as the instructions say, put the data in place, and
   follow each scenario yourself. A step that cannot be followed is
   corrected; a wrong result is a defect: stop and report it.
4. Run `python .lintel/tools/uat_book.py <folder>` and `spec_check.py`, and
   commit. Give the user the page to open, the address and the time it takes.

## When the answers are back

5. Run `python .lintel/tools/uat_results.py <folder>` and read
   `uat-summary.md` and each screenshot. Reproduce each failure.
6. Sort each one with the user, and write it under Progress in the plan:
   - **Defect**: it breaks a criterion. It becomes a new task of this plan,
     naming the scenario; `run` builds it.
   - **Scenario unclear**: the application is right; rewrite the scenario.
   - **New request**: the application does what the spec says. It becomes a
     draft in `docs/changes/` and does not hold this plan, unless the user
     says so.
   - **Environment or data**: correct that.
7. After the corrections, write a page with what failed and what the
   corrections touched:
   `python .lintel/tools/uat_book.py <folder> --only S-03,S-07 --round 2`.
   Repeat from step 5.
8. If the user accepts it with scenarios that do not pass, write what they
   said on the plan's line: `Test book: <folder>, accepted on <date> by
   <name>: <scenarios and why>`.

## Exit check

- `python .lintel/tools/uat_results.py <folder> --require-complete`
  succeeds, or the plan's line says who accepted what is left.
- Every failure is sorted, and every defect has a test that failed first.

## Then

Stop. The user approves the merge; `ship` comes next, in a fresh session.
