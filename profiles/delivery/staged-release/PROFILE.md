# Delivery: staged release (DEV, UAT, PROD)

Production keeps running on the last accepted release while development
continues. Finished changes are grouped into a release, packaged for UAT,
tested by users from a generated test book, signed off, then promoted.

## Environments

| | DEV | UAT | PROD |
|---|---|---|---|
| Purpose | development and integration | acceptance testing by users | live use |
| Receives | every merge to the main branch | a release candidate | an accepted release |
| Deployed by | the pipeline, automatically | the pipeline, on request | the pipeline, triggered by a person |
| Agents | full access | deploy through the pipeline only | no access, no credentials |
| Data | synthetic | realistic; no production personal data unless masked | real |

The project's own details are in `docs/environments.md`.

## Conventions

- **Build once, promote the same build.** The package tested in UAT is the
  one deployed to PROD. Nothing is rebuilt between the two; only
  environment configuration differs.
- **Branches.** `main` feeds DEV. A release is cut as `release/<version>`.
  After the cut, only fixes for acceptance failures enter that branch, and
  each is merged back to `main`. PROD is always at a tagged version.
- **Every release has a folder**, `docs/releases/<version>/`, holding its
  record, the scenarios, the test book, the testers' results and the
  sign-off.
- **Migrations are backward compatible across one release.** A schema
  change is made in two steps: this release adds (new columns, tables,
  nullable or defaulted) and the code works with both shapes; a later
  release removes what is no longer used. The previous version must be able
  to run against the new schema, so that rolling back the application does
  not require rolling back the data.
- **Contracts are stable across the switch.** The same rule applies to
  integration contracts and the reporting layer: add first, remove in a
  later release.
- **Unfinished work is hidden** behind a switch that is off in UAT and
  PROD, so the main branch can always be released.
- **A change request found during acceptance is not a defect.** It goes to
  the `amend` or change workflow for a later release.
- **Agents never record an acceptance.** A tester's answer comes from the
  tester's results file; the sign-off is written by a named person.

## Checks

| Check | Enforced by |
|---|---|
| The build deployed to PROD is the one accepted in UAT | pipeline compares the package identifier with the release record |
| Previous version runs against the new schema | CI job: migrate, then run the previous release's tests |
| Sign-off present before promotion | pipeline step reading the release record |
| Every scenario passed, or was waived by name | `.lintel/tools/uat_results.py --require-complete`, plus the waivers in the record |
| Fix on a release branch is also on `main` | CI check on merge |

## At skeleton

Create the three environments and the pipeline path DEV to UAT to PROD, and
fill in `docs/environments.md`. Prove the promotion by taking the empty
skeleton through all three with the same build. If an environment does not
exist yet, record the gap as a decision with a date.

## At plan

Flag every task that changes the schema, an integration contract or the
reporting layer, and state how the previous release keeps working with it.

## At build

Keep the previous release working against the new schema and contracts.
Put unfinished features behind a switch.

## At review

A migration that removes or renames something the previous release still
uses is a blocking finding. So is a switch that defaults to on.

## At ship

Under this profile `ship` promotes an accepted release; it does not ship a
single change.

- Before anything else, check that `docs/releases/<version>/release.md`
  carries the acceptance sign-off and that the package identifier is the
  one deployed in UAT. If either is missing, stop.
- The staging step is already satisfied by UAT; do not redeploy there.
- Write the switch-over plan in the release record: order of steps, backup,
  the window, who is informed, what is checked after, and the point of no
  return if there is one.
- Rehearse the migration and the rollback on a copy of PROD.
- After promotion: tag the version, merge the release branch back to
  `main`, and list in the record the removals deferred to a later release.
- `docs/release-log.md` holds promotions to PROD only, hotfixes included.

## At measure

The record names the version in PROD, and figures from UAT are never used
as results. A proposed change waits for the next release; it never enters
one already in acceptance. A defect found in PROD goes through `hotfix`
or the next release, as the user decides.

## At triage

An alert from PROD whose proposal is a fix goes through `hotfix` or the next
release, as the user decides; one from another environment through `fix`.

## At amend

State which releases in progress the amendment touches. An amendment never
enters a release already in acceptance; it waits for the next one.

## When adopted

For a project that started with continuous delivery and now has, or is
about to have, a production:

- Tag what is running in production as the baseline version. If nothing is
  in production yet, the first release under this profile is the baseline.
- Create the UAT environment and the pipeline path DEV to UAT to PROD. Fill
  in `docs/environments.md`, including who signs off and who triggers
  production.
- Remove any way of deploying to production other than the pipeline, and
  any production credential an agent could reach.
- Protect the main branch and the production tags.
- Add the check that runs the previous release's tests against the new
  schema, starting from the baseline.
- Create `docs/releases/<baseline>/release.md` describing what the baseline
  contains, as the reference for the next release's compatibility checks.
- Work merged but not yet in production goes into the first release cut
  under this profile; do not ship it by the old path.
