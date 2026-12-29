# 0031: Delivery results and cost are read from files

Date: 2026-12-29
Status: accepted

## Context

Nothing said how often a project releases, how often that goes wrong, or what
a plan costs. The status page shows only what files in the project say.

## Decision

- `ship` adds a row per release to `docs/release-log.md`. `status.py` works
  out the four usual measures: frequency, failures, recovery, lead time.
- `cost.py` reads the sessions the coding tool keeps on the machine, gives
  each to the plan it names most often, and writes one line in the plan.
- Cost is in tokens, and in money only where the tool recorded it.
- Where each tool keeps its sessions is written by the installer.

## Alternatives considered

- Git tags as releases: they do not say which one failed.
- Asking the agent what it used: it does not know.
- A price list: it would be out of date, and is wrong for a subscription.

## Consequences

- The figures are as true as the log. A failure nobody writes down counts as a
  success.
- Cost must be written on the machine where the plan was built, by hand or by
  `ship`. Sessions in a container are lost.
- The tools may change how they store sessions; tests hold the form of today.
