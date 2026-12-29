# Plan NNN: <name>

Status: draft | approved on <date> | needs replanning (change NNN) | done on <date>
Work: slice <n> of the spec | `docs/changes/NNN-name.md`
Criteria: <identifiers: AC-n, or AC-<AREA>-n in a spec split by area>
Size: <n> tasks, about <n> lines of logic changed | mechanical: <tool or rule>, no behaviour changed
Test book: docs/trials/NNN-name/ | none: <why a person has nothing to try>

## Approach

What will be done, and the alternative that was rejected.

## Interfaces

Each type, signature, endpoint and module boundary this adds or changes,
written out. Read this before approving.

## Reuses

Existing code this builds on.

## Files

Created or changed. Mark those under a `Human reads` path of
`docs/architecture.md`.

## Tasks

Add `[parallel]` after the number only for a task that shares no file,
migration or shared component with another.

- [ ] 1. <what> (AC-n). Done when: `<command or observation>`
- [ ] 2. <what> (AC-n). Done when: `<command or observation>`

## Needs agreement

Schema changes, new dependencies, changes to shared components.

## Out of scope

## Progress

Dated notes: surprises, decisions, approaches ruled out. The `run` workflow
adds a line here when it hands a task to a builder (`task 3 started`).
