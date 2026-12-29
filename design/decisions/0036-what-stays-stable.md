# 0036: What stays stable is listed, and tested

Date: 2026-12-29
Status: accepted

## Context

A project keeps its documents for years, and its CI calls Lintel's tools by
name. Nothing said which of these may change.

## Decision

- `docs/stability.md` promises commands, names, document formats, identifiers
  and profile fields until version 2, and says what is not promised.
- `tests/stable.json` lists them. A test fails when one disappears, and when a
  new one is not listed.
- The wording of workflows is not promised: it has to improve.

## Alternatives considered

- Promising everything: instructions could no longer be corrected.
- Promising in words only: the first removal by accident would break it.

## Consequences

- A name chosen badly stays until version 2.
- The promise was made after use on small projects only. A real, large project
  may show a format that has to change, and that would need version 2.
