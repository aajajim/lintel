# 0008: The check command has two levels, one of which needs no network

Date: 2026-12-21
Status: accepted

## Context

The skeleton wired every check behind a single command, run before each
commit and in CI. Several stack profiles require a dependency audit, which
queries a vulnerability database. On the first project built end to end
with Lintel, a commit made without network access failed for that reason
alone: the code was sound and the hook refused it. Builders run the check
after every task, so one unreachable service stopped a whole plan.

## Decision

- A project still has one check command, with two levels. `check` runs
  every check that needs no network. `check --full` runs `check`, then the
  checks that need it.
- Each row of a stack profile's `Checks` table says which it is, in a
  `Needs network` column (`yes` or `no`). `yes` means the check must reach
  a service outside the machine it runs on; a local container or file is
  `no`.
- Builders, `run` and the pre-commit hook use `check`. CI runs
  `check --full` on every push, and merge, ship and release require it
  green.
- `check` prints one line for each check it left to `check --full`.
- The installer prints a note for a stack profile whose table has no such
  column and treats its checks as `no`, so an external profile written
  before 0.8.0 keeps working.

## Alternatives considered

- Keep one level and let the audit fail softly offline: a check that
  sometimes does not run without saying so is worse than no check.
- Move the audit out of the check command into CI only: the project then
  has two places that define what "checked" means, and they drift.
- Cache the vulnerability database locally: depends on the tool, ages
  silently, and does not help the other network checks.
- Make a missing column an installer error: breaks every external profile
  on update for a column whose safe default is obvious.

## Consequences

- A vulnerable dependency is found at the push, not at the commit. Under
  both rigor profiles it still cannot be merged.
- Which checks are `yes` is a judgement made in each profile. The rule of
  thumb is in `docs/creating-a-profile.md`.
- Projects installed before 0.8.0 keep their single command until they
  split it; the workflows then read `check` as that command.
