# 0003: Delivery mode is a profile that can change during a project

Date: 2026-12-05
Status: accepted

## Context

A project usually starts locally, where shipping each change on its own is
enough. Once there is a production to protect, changes must be grouped,
tested by users and signed off before promotion. Imposing that from day one
would be ceremony; never offering it would leave grown projects exposed.

## Decision

Delivery is a profile kind with exactly one profile per project:
`continuous` by default, `staged-release` for DEV, UAT and PROD. Moving
from one to the other, like any change of profile, goes through the
`reprofile` workflow, which applies the new profile's `When adopted`
section and plans the gaps.

## Consequences

- The stricter workflows (`release`, `accept`, `hotfix`) exist only in
  projects that need them.
- The `ship` workflow has two meanings depending on the profile: ship one
  change, or promote an accepted release.
