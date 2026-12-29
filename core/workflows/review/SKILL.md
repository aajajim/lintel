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
`docs/architecture.md`, the plan, the integration contracts, the profile documents in
`.lintel/profiles/` and the decision records. Do not rely on the author's
account of what the change does.

## Steps

1. Read the plan and list the acceptance criteria the change claims.
2. Read the whole diff before judging any part of it.
3. For each claimed criterion, find the test that proves it (its
   `Proved by:` line names it, if it has one) and ask whether that test
   would fail if the behaviour were missing. A criterion with no such test
   is a finding. (`spec_check.py`, in `check`, finds a named test that does
   not exist; it cannot tell whether the test proves the criterion.)
4. Look for defects in this order:
   - **Correctness.** Wrong results, unhandled cases, broken existing
     behaviour, a broken invariant or business rule.
   - **Security.** Missing authorisation, unvalidated input, secrets,
     unsafe output, dependencies that are new, unnecessary or do not exist.
   - **Tests.** Tests removed, weakened, skipped, or mocking away the thing
     under test; a test that asserts only that something ran; a criterion
     with no failure-path test; a row in `docs/test-changes.md` whose
     reason does not hold.
   - **Structure.** Layer rules broken, logic in the wrong layer, an
     external system's client library used outside its own adapter (in
     another adapter too), code that duplicates something already in the
     repository. A data pattern
     missing from an entity the spec's `Data patterns` table names, or
     applied to one it does not name.
   - **Interface.** Missing empty, loading or error states, values that
     bypass the design system, components recreated instead of reused,
     wording that departs from the glossary.
   - **Documentation.** A public function whose documentation does not
     let a caller use it without opening it: purpose, a parameter, the
     return value or a raised error missing, or no longer matching the
     code. A class or interface without its attributes or its contract. A
     call that is not self-evident with no example. A critical or
     non-obvious passage with no comment giving the reason, and a comment
     that only repeats the code. A change to how the project is installed, configured,
     run or checked that `README.md` does not show. A new folder, building
     block, outside system, entity or main flow that
     `docs/architecture.md` does not show, or one it still shows after
     removal.
   Then apply the `At review` section of every profile.
5. Run the check command, the end-to-end tests and
   `python .lintel/tools/test_guard.py` yourself. Run the mutation tool
   the stack profile names on the files the change touched; each mutant
   that survives in changed code is a finding, with the line and the
   mutation.
6. Rate the change with `python .lintel/tools/risk.py` and copy its level
   and reasons into the record. Read every file it names as high. If you
   see a risk it missed, raise the level and say why; never lower it.
7. Measure the change with `python .lintel/tools/change_size.py`: lines of
   logic, with tests, documents, comments and docstrings set aside. Over
   the limit in the standing rules (or the project's own), that is a
   `should fix` finding: say where it could have been split. For a plan
   marked mechanical there is no limit; check instead that
   `test_guard.py` reports nothing, that no test's assertions changed,
   and that every change is the one transformation the plan names. Any
   change of behaviour in it is a blocking finding. List the files under a `Human reads` path of
   `docs/architecture.md`.
8. Write the findings. Each has a file and line, what is wrong, and a
   concrete situation in which it fails. Rank each as blocking, should fix,
   or minor. Leave out anything you cannot tie to a concrete failure or a
   written rule.
9. Give a verdict: ready to merge, or not ready with the blocking findings.
10. Write the review record from `.lintel/templates/docs/reviews/review.md`
   as `docs/reviews/<plan number>-<name>.md` (`-round-2` for a second
   review). It is what the person approving the merge reads, so it shows
   evidence, not conclusions alone. If you are an agent that may not write
   files, return the record as your report; the session that called you
   saves it unchanged.

## Exit check

- Every claimed criterion has been traced to a test.
- Every blocking finding states a concrete failure.
- The check command, `test_guard.py` and the mutation tool were run by the
  reviewer and their output is in the record.
- The review record exists and names what was not verified.

## Then

Stop. Fixes are made by the `build` workflow in another session, then
reviewed again. A person approves the merge; this review does not.
