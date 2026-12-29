# 0033: A new version is tried beside the one in service

Date: 2026-12-29
Status: accepted

## Context

The starter stopped the old version to start the new one. Every deployment
interrupted the service, and a fault reached every caller until someone acted.

## Decision

- A proxy is always in front. A new version starts beside the old one and
  takes over once it is healthy; a rollback goes the same way.
- With a share, it first gets that part of the callers for some minutes. It is
  taken back when it is unhealthy, breaks an alert rule of its own, or got too
  few requests to be judged.
- Figures carry the version, so a version is never judged by the errors of
  one tried just before.
- `delivery/progressive` asks for this in any stack. `delivery/continuous`
  stays the default: most services have too little traffic to judge by.

## Alternatives considered

- A cluster with a rollout controller: right for many machines, far too much
  for one.
- Feature switches only: they hide a feature, not a fault in the release.

## Consequences

- Two versions share the database for a while, so a schema changes in two
  releases. This was already needed for a rollback.
- The machine needs memory for both.
- A caller without cookies can meet both versions while one is tried.
