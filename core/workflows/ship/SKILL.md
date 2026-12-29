---
name: ship
description: Take a reviewed change through release: final checks, scans, migration safety, staging, production through the pipeline, verification and rollback readiness. Use when a plan is complete and its review verdict is ready to merge.
---

# Ship

Goal: the change runs in production, has been verified there, and can be
rolled back. The agent prepares and verifies; the pipeline deploys; a person
approves.

The agent never holds production credentials and never deploys to
production by hand.

## Steps

1. Confirm the preconditions: the plan is complete, its record in
   `docs/reviews/` has the verdict ready to merge, its test book, if it
   names one, is accepted (`status.py --text` says so), and a person has
   approved the merge, or the pipeline made it under light approval (its
   commit says `Light-approval: yes`). If any is missing, stop.
2. Confirm CI, which runs `check --full`, is green on the merged main
   branch, from a clean checkout. Use that checkout to follow `README.md`
   step by step: install, check, run. A step that fails or is missing is
   corrected in the README before the release, as a fix through `build`.
3. Run the scans and read their output: secrets, dependency
   vulnerabilities, static analysis. A new finding blocks the release or
   gets a written, approved exception.
4. Check each migration: it has been applied to a copy of realistic data,
   it can be reversed or a backup-and-restore path is written down, and it
   does not lock or drop anything the running version still uses.
5. Check configuration: every new setting and secret exists in the staging
   and production environments, and none is in the repository.
6. Apply the `At ship` section of every profile in
   `.lintel/profiles/`.
7. Deploy to staging through the pipeline. Run the end-to-end tests there
   and walk through the acceptance criteria of the change.
8. Write the release notes from the plan and the commits: what changed for
   users, what changed for operators, and how to roll back.
9. Tag the version.
10. Ask a person to trigger the production deployment through the pipeline.
11. Verify in production: health endpoint, error rate in the logs, no alert
    raised, and one real pass through the main flow the change affects.
    Then add the release's row to `docs/release-log.md`, created from
    `.lintel/templates/docs/release-log.md` if missing: `ok`, or `failed`
    with its times if it had to be rolled back. A release that ends a
    failure also fills in `Restored at` on the row of the one that failed.
12. Mark the plan as done, and update the status of the spec (or of its
    area files) or of the change document. Close the record in
    `docs/alerts/` that the change answers, once its alert has stopped. Run
    `python .lintel/tools/cost.py --write`, which writes in each plan what
    it cost.
13. If the project has a brief and no record in `docs/outcomes/` is still
    due, open the next one from
    `.lintel/templates/docs/outcomes/outcome.md`: one row per success
    measure with its target, and the status `due on <date>`, from the
    brief's earliest `Read after`. Agree the date with the person if the
    brief gives none. Tell them to run the `measure` workflow then.

## Exit check

Show the evidence for each line.

- CI green on the released commit, with `check --full`.
- Scans clean, or exceptions approved in writing.
- Migrations rehearsed and their reverse path stated.
- Staging end-to-end tests pass.
- Production verification done after deployment.
- The rollback command or procedure is written in the release notes.
- If there is a brief, a record in `docs/outcomes/` says when the results
  will be read.

## If production verification fails

Roll back first, through the pipeline, then investigate. Write what
happened under Progress in the plan.
