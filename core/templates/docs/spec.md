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

Response times, availability, accessibility level.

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
