---
name: accept
description: Process the testers' results for a release in UAT, sort each failure, drive the fixes and retests, and prepare the sign-off for a named person. Use each time results files come back, in projects with the staged-release delivery profile.
---

# Accept

Goal: every scenario of the release passed by a tester or waived by a named
person, every failure explained, and a sign-off written by the business
owner.

Never record an answer or an approval on someone's behalf.

## Steps

1. Check the results files are in `docs/releases/<version>/results/`, then
   run `python .lintel/tools/uat_results.py docs/releases/<version>`.
2. Read `uat-summary.md`. For every failure and blocked scenario, read the
   tester's comment and open each screenshot.
3. Reproduce each failure in UAT where you can, following the scenario's
   steps with the tester's values.
4. Sort each one with the user, and write the result on its `Triage` line
   in the release record, not in the generated summary:
   - **Defect**: the system does not do what the spec says; name the
     criterion it breaks.
   - **Scenario unclear**: the system is right; the scenario misled the
     tester. Rewrite the scenario.
   - **New request**: the system does what the spec says, and the tester
     wants something else. It goes to a change or the `amend` workflow for
     a later release, and does not block this one unless the user decides
     the release is not acceptable without it.
   - **Environment or data**: fix UAT, not the application.
5. For the defects, write one fix plan on the release branch with the
   `plan` workflow and build it with `run`. Each fix is merged back to the
   main branch as well.
6. Build a new package, record its identifier, redeploy to UAT, and
   generate a retest book with only the scenarios to run again:
   `python .lintel/tools/uat_book.py docs/releases/<version> --only S-03,S-07 --round 2`.
   Include every scenario that failed or was blocked, and those touching
   what the fixes changed.
7. Repeat from step 1 when the new results come back. The summary always
   uses each tester's latest answer.
8. When every scenario passes, or the remaining ones are waived, prepare
   the sign-off section of the release record: the summary figures, each
   waiver with its reason and who decided it, and the list of requests
   deferred. Ask the business owner to write their name and the date.

## Exit check

- `python .lintel/tools/uat_results.py docs/releases/<version> --require-complete`
  succeeds, or every scenario that does not pass has a named waiver.
- Every failure has a triage and an outcome in the release record.
- The package identifier in the record is the one the last round tested.
- The sign-off line is filled in by a person.

## Then

Stop. Tell the user the release is ready to promote with the `ship`
workflow, in a fresh session.
