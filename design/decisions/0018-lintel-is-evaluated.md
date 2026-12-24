# 0018: Changes to Lintel are judged by an evaluation

Date: 2026-12-24
Status: accepted

## Context

The repository's tests check that files are well formed and that text is
present. They cannot say whether a workflow's wording makes agents produce
better work. Research on context files found no gain in task success and
a cost increase of more than a fifth; the only way to know whether a rule
of Lintel helps is to measure.

## Decision

- `evals/` holds a reference task (an invented ledger library with an
  approved spec and plan, and hidden tests) and `run.py`, which installs
  one or two Lintel checkouts, drives any agent command through the
  `build` workflow, and scores hidden tests, the project check, a
  mutation score of the agent's own tests, weakened tests, time and cost.
- A stand-in agent makes the harness testable offline.
- The reference task is the one exception to the rule that no project
  artifact lives in this repository: it is invented, lives under
  `evals/reference/`, and exists only to be built by an agent.

## Alternatives considered

- A public benchmark: measures the model and the tool, not the framework
  wrapped around them.
- Evaluating every workflow from the start: a brief or a spec has no
  hidden test to score. `build` is where correctness can be measured;
  others follow when a score for them exists.

## Consequences

- An evaluation costs model usage; the task is small to keep that low.
- One small task is a smoke signal, not proof. The README says so.
