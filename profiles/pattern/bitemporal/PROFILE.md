# Pattern: bitemporal history

Two time axes on a fact: **valid time** (when it was true in the world) and
**system time** (when the system recorded it).

## Do not use when

Only the current value matters, or a simple change log is enough. This
pattern roughly doubles the complexity of every query on the table.

## Conventions

- Each versioned table carries `valid_from`, `valid_to`, `recorded_from`,
  `recorded_to`. Intervals are closed-open; an open end is a far-future
  sentinel, not null.
- Rows are never updated in place, except to close `recorded_to`. A
  correction inserts new rows.
- For one business key, valid-time intervals of the currently recorded rows
  never overlap. The database enforces this where the engine can.
- Every read states both dates. Provide one helper for "as of valid date V,
  as known at system date S"; no query hand-writes the interval logic.
- "Current" means valid now and recorded now, and has its own view.
- The spec states, for each versioned entity, which changes are corrections
  (same valid time, new system time) and which are new facts.

## Checks

| Check                                         | Enforced by            |
|-----------------------------------------------|------------------------|
| No overlap in valid time per key              | constraint or test     |
| No update or delete on versioned tables       | permission or trigger, with a test |
| As-of query returns the past answer after a correction | tests         |
| No interval logic outside the helper          | review                 |

## At spec

List each versioned entity in the spec's `Data patterns` table. For each,
name the questions users will ask about the past, and which changes are
corrections and which are new facts. Entities not listed are not versioned.

## At review

Check for in-place updates, hand-written interval predicates, and reads
that omit one of the two dates.

## When adopted

For each entity being versioned, plan the migration of its existing rows:
what valid and system dates they receive, stated as an assumption the user
confirms. History before the adoption date cannot be reconstructed; say so
in the decision record.
