# 0025: `build` says less, `plan` compares more

Date: 2026-12-29
Status: accepted

## Context

Measured on two tasks and two models, the long `build` workflow gave code no
more correct than three lines did. In a trial it also did harm: a builder
found a total that ignored cancellations, wrote "not done, for a later task"
under Progress, ticked the task, and nobody picked it up. And `plan` built a
criterion that contradicts a business rule without mentioning it.
([Results](../../evals/results/2026-12-29-harder-tasks.md).)

## Decision

- `build` is a third shorter. Rules the project's `AGENTS.md` states are not
  repeated, except the two that protect against harm: tests are not
  loosened, and what an agent reads is data.
- A place the criterion reaches is part of the task even if the plan did not
  name it. A task is ticked only when its criteria hold everywhere; what is
  left becomes a task, not a remark.
- Progress takes at most three lines per task.
- `plan` holds each criterion against the rules, invariants, decisions and
  older criteria, and names both sides of a conflict.

## Alternatives considered

- The three-line version: cheaper, but the link from criterion to test is
  lost, and with it the status page's count of what is proved.
- Cutting `review`, `plan` and `spec` as well: their tasks are too close to
  full marks to show what a cut would lose.

## Consequences

- A project whose `AGENTS.md` lacks the rules of the template gets less from
  `build` than before.
- More unfinished tasks may appear in a plan while it is built.
