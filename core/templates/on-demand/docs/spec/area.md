# Spec area: <name>

Prefix: `<AREA>`
Status: draft | approved on <date>
Index: `docs/spec/README.md`, which holds roles, data patterns, security,
quality, boundaries, slices and non-goals for every area.

## Scope

What this area covers, and what it leaves to other areas.

## Flows

One numbered list of steps per user goal.

## Screens

For each screen: purpose, content, and its empty, loading and error states.

## Data

| Entity | Source | Volume | Retention |
|--------|--------|--------|-----------|

## Files

| Direction | Format | Size limit | On a bad file |
|-----------|--------|------------|---------------|

## Business rules

The rules from `docs/domain/rules.md` that apply here, by identifier, each
with one worked example and one edge case.

## Acceptance criteria

Numbered with this area's prefix, never renumbered or reused. A criterion
may carry a `Proved by:` line naming the tests that prove it. In a spec
written from an existing codebase every criterion carries one, with `none`
where no test exists yet.

- AC-<AREA>-1: WHEN <condition> THE SYSTEM SHALL <behaviour>
  Proved by: <test file and test name>

## Open questions

| Question | Assumption until answered |
|----------|---------------------------|
