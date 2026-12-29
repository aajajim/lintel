# Spec: <name>

Status: draft | approved on <date>
Brief: `docs/brief.md`

This spec is split by functional area: one file per area in this folder,
and this index for what all areas share. Each area has its own criterion
prefix, and its criteria are numbered `AC-<AREA>-1`, `AC-<AREA>-2`, and so
on. A prefix is 2 to 8 capital letters. Once declared, a prefix is never
changed or given to another area, and a criterion identifier is never
renumbered or reused. Criteria that existed before the spec was split keep
their `AC-n` identifiers in the area they moved to.

## Areas

One row per area. A new area is declared here before its file is written.

| Area | File | Prefix | Status | What it covers |
|------|------|--------|--------|----------------|
| <name> | `docs/spec/<area>.md` | `<AREA>` | draft | |

## Users and roles

| Role | Can see | Can do |
|------|---------|--------|

## Data patterns

One row per entity that uses a data pattern. A pattern applies only to the
entities named here. Leave empty if none is needed.

| Entity | Area | Pattern | Why this entity needs it | Decision record |
|--------|------|---------|--------------------------|-----------------|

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

## Boundaries

- Always:
- Ask first:
- Never:

## Slices

A slice may take criteria from several areas.

| # | What the user can do | Criteria |
|---|----------------------|----------|
| 1 |                      |          |

## Non-goals

Repeated from the brief.

## Open questions

Questions that concern several areas. Those of one area stay in its file.

| Question | Assumption until answered |
|----------|---------------------------|
