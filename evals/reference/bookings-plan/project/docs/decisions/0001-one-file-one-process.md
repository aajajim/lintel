# 0001: One data file, one process

Date: 2026-01-20
Status: accepted

## Context

The data is small: a few hundred bookings a month.

## Decision

`Store` reads the JSON file once, when it opens, and writes the whole file
after each change. One process at a time uses it.

## Consequences

Nothing to install or administer. A second process working on the same file
would overwrite the changes of the first; needing one reopens this decision.
