# Release <version>

Status: candidate | in acceptance | accepted | in production | withdrawn
Branch: `release/<version>`      Package: <identifier of the build>
Previous release in PROD: <version>

## Scope

| Change or plan | Criteria | Notes |
|----------------|----------|-------|

Left out, and why:

## Compatibility with the previous release

- Schema changes, and how the previous version keeps working:
- Integration contracts:
- Reporting layer:
- Removals deferred to a later release:

## Configuration

New or changed settings and secrets, per environment.

## Acceptance

Test book: `uat-test-book.html`      Results: `uat-summary.md`

### Rounds

| Round | Package | Sent on | Results in | Pass | Fail | Blocked | Not run |
|-------|---------|---------|------------|------|------|---------|---------|

### Triage of failures

| Scenario | Tester | Kind (defect, scenario unclear, new request, environment) | Outcome |
|----------|--------|-----------------------------------------------------------|---------|

### Waivers

| Scenario | Reason | Decided by |
|----------|--------|------------|

### Requests deferred to a later release

### Sign-off

Filled in by the business owner, never by an agent.

- **Accepted by:** <name>, <role>, <date>

## Switch-over plan

- Window and who is informed:
- Steps in order:
- Backup taken:
- Checks after deployment:
- Rollback procedure, and the point after which it no longer applies:

## After the release

- Tagged and merged back to `main` on:
- What happened that was not planned:
