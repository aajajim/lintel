---
name: hotfix
description: Fix a defect in production without waiting for the next release and without carrying unfinished work, then bring the fix back into development. Use for an urgent production defect, in projects with the staged-release delivery profile.
---

# Hotfix

Goal: the smallest fix that removes the defect in PROD, tested in UAT,
promoted, and present in every branch that will be released later.

A hotfix fixes a defect. Anything else waits for a release.

## Steps

1. State the defect: what happens, since when, who is affected, and the
   identifier of the acceptance criterion or business rule it breaks. If it breaks none, it
   is a change request, not a hotfix; stop and say so.
2. Branch `hotfix/<version>` from the tag now in PROD, never from `main`.
3. Write a test that reproduces the defect and fails, named after the
   criterion and added to its `Proved by:` line if it has one. Then make
   the smallest change that passes it. No refactoring, no other fix.
4. Run the full check, then the `review` workflow on the diff.
5. Create `docs/releases/<version>/` with a short release record and a
   `scenarios.json` holding the scenario that shows the defect is gone and
   the scenarios around what the fix touches.
6. Build the package once, deploy to UAT, generate the test book and get it
   answered. Follow the `accept` workflow; the sign-off may be given by the
   person designated for urgent fixes in `docs/environments.md`.
7. Promote with the `ship` workflow.
8. Bring the fix forward the same day: merge it into `main` and into any
   open `release/` branch, with its test. Check the test passes there.
9. Record in the release record how the defect reached PROD and which check
   would have caught it. Add that check.

## Exit check

- The reproducing test failed before the fix and passes after.
- The diff contains only the fix and its test.
- The fix and its test are on `main` and on every open release branch.
- The release record names the missing check and where it was added.
