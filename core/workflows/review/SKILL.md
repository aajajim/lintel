---
name: review
description: Review a finished change against the spec and the plan from a fresh context, and report ranked findings without fixing them. Use when a plan is complete and before merging.
---

# Review

Goal: an independent judgement of whether the change is correct, safe and
consistent with the codebase, written by a reviewer who did not see it being
built.

Run this in a fresh session or a separate agent. Change no code.

## Inputs

Use only these: the diff against the main branch, the spec
(`docs/spec.md`, or `docs/spec/` for a spec split by area), `docs/domain/`,
the plan, the integration contracts, the profile documents in
`.lintel/profiles/` and the decision records. Do not rely on the author's
account of what the change does.

## Steps

1. Read the plan and list the acceptance criteria the change claims.
2. Read the whole diff before judging any part of it.
3. For each claimed criterion, find the test that proves it (its
   `Proved by:` line names it, if it has one) and ask whether that test
   would fail if the behaviour were missing. A criterion with no such test,
   or a `Proved by:` line naming a test that does not exist, is a finding.
4. Look for defects in this order:
   - **Correctness.** Wrong results, unhandled cases, broken existing
     behaviour, a broken invariant or business rule.
   - **Security.** Missing authorisation, unvalidated input, secrets,
     unsafe output, dependencies that are new, unnecessary or do not exist.
   - **Tests.** Tests removed, weakened, skipped, or mocking away the thing
     under test.
   - **Structure.** Layer rules broken, logic in the wrong layer, an
     external system's client library used outside its own adapter (in
     another adapter too), code that duplicates something already in the
     repository. A data pattern
     missing from an entity the spec's `Data patterns` table names, or
     applied to one it does not name.
   - **Interface.** Missing empty, loading or error states, values that
     bypass the design system, components recreated instead of reused,
     wording that departs from the glossary.
   - **Documentation.** A new module, public class or public function
     with no statement of its purpose, or one that no longer matches what
     the code does. A change to how the project is installed, configured,
     run or checked that `README.md` does not show. A new folder, building
     block, outside system, entity or main flow that
     `docs/architecture.md` does not show, or one it still shows after
     removal.
   Then apply the `At review` section of every profile.
5. Run the check command and the end-to-end tests yourself.
6. Write the findings. Each has a file and line, what is wrong, and a
   concrete situation in which it fails. Rank each as blocking, should fix,
   or minor. Leave out anything you cannot tie to a concrete failure or a
   written rule.
7. Give a verdict: ready to merge, or not ready with the blocking findings.

## Exit check

- Every claimed criterion has been traced to a test.
- Every blocking finding states a concrete failure.
- The check command was run by the reviewer and its output is shown.

## Then

Stop. Fixes are made by the `build` workflow in another session, then
reviewed again. A person approves the merge; this review does not.
