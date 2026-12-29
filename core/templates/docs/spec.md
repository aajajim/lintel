# Spec: <name>

Status: draft | approved on <date>
Brief: `docs/brief.md`

## Users and roles

| Role | Can see | Can do |
|------|---------|--------|

## Flows

One numbered list of steps per user goal.

## Screens

For each screen: purpose, content, and its empty, loading and error states.

## Data

| Entity | Source | Volume | Retention |
|--------|--------|--------|-----------|

## Data patterns

One row per entity that uses a data pattern. A pattern applies only to the
entities named here. Leave empty if none is needed.

| Entity | Pattern | Why this entity needs it | Decision record |
|--------|---------|--------------------------|-----------------|

## Files

| Direction | Format | Size limit | On a bad file |
|-----------|--------|------------|---------------|

## Business rules

Each rule with one worked example and one edge case.

## Security

Data sensitivity, authentication, authorisation, audit.

## Quality

Volumes, browsers, accessibility level.

## Service targets

What a running service promises, never renumbered. Each has an alert that
says when the promise is being broken: the rule's file, which names the
identifier, or `not yet` until the skeleton connects it. For a product nobody
runs as a service, write `None: <reason>` instead of the table.

| ID | What is promised | Target | Alert |
|----|------------------|--------|-------|
| ST-1 | It answers, its database included | <99.5 %> of the time, over 30 days | not yet |
| ST-2 | Requests do not fail | less than <1 %> | not yet |
| ST-3 | It is fast enough | 95 requests in 100 within <500 ms> | not yet |

## Acceptance criteria

Numbered `AC-1`, `AC-2`, never renumbered or reused. A criterion may carry a
`Proved by:` line naming the tests that prove it.

- AC-1: WHEN <condition> THE SYSTEM SHALL <behaviour>
  Proved by: <test file and test name>

## Boundaries

- Always:
- Ask first:
- Never:

## Slices

| # | What the user can do | Criteria |
|---|----------------------|----------|
| 1 |                      |          |

## Non-goals

Repeated from the brief.

## Open questions

| Question | Assumption until answered |
|----------|---------------------------|
