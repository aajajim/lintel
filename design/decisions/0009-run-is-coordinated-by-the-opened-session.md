# 0009: `run` is coordinated by the session the person opened

Date: 2026-12-21
Status: accepted

## Context

`run` hands each task of a plan to a fresh builder agent and verifies the
result. On the first project built end to end with Lintel, the person's
session delegated the whole `run` to an agent. That agent could not start
builders, because in the tool used an agent cannot start other agents, and
it could not ask the person anything. It stopped before the first task,
which was the right outcome, but nothing in the workflow said so: it could
as well have built all twenty-nine tasks in its own context, which is what
`run` exists to prevent.

## Decision

- `run` states who coordinates: the session the person opened. Only that
  session starts builders and reviewers and asks questions.
- A coordinator that was itself started as an agent builds nothing and
  returns a report saying `run` must be started from the main session.
- The section for tools without agents becomes `When agents cannot be
  started` and covers both cases with the same instruction: never simulate
  builders in one session.
- `[parallel]` in a plan is a permission. The coordinator may build such
  tasks one after another, and should on a small machine.

## Alternatives considered

- Let a delegated coordinator build the tasks itself, one after another:
  one context for a whole plan, the failure the workflow is meant to avoid.
- Describe each tool's nesting rules in the workflow: tool-specific, and
  they change. The rule is stated in terms any tool satisfies or not.
- A third agent kind, "coordinator": it would meet the same limit.

## Consequences

- The main session keeps a longer context during a `run`. The workflow
  already tells it to keep only each builder's short report.
- A person who wants a whole lifecycle run unattended still needs one
  session that stays open; this is stated in the README's limits.
