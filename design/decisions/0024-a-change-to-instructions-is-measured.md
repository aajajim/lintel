# 0024: A change to instructions is measured

Date: 2026-12-29
Status: accepted

## Context

The first comparison (0.12.0) could not say whether `build` helps: the
three-line version of it also got full marks. Only `build` could be
evaluated, and nothing asked for an evaluation when a workflow changed.

## Decision

- Four more reference tasks: a harder `build` task on existing code, a
  change with planted defects for `review`, and documents with planted
  contradictions for `plan` and `spec`.
- Planted problems are found by patterns, one statement at a time, and the
  runner lists what else was reported. No model judges another.
- A pull request that changes a workflow or an agent carries a result, or
  a line with the reason for none. CI checks that one of the two is there.
- `claude_agent.py` can be held to the usage a Claude plan includes. It
  reads what each session reports and starts no other once extra usage is
  in use.

## Alternatives considered

- A model as the judge: reads more like a person, but costs as much again,
  and its own errors would need measuring.
- Running evaluations in CI: needs a credential in the repository and
  spends on every push.
- Requiring a result with no way out: a spelling correction would cost an
  evaluation, and the rule would be worked around.

## Consequences

- Patterns miss a problem described in unforeseen words. A sample of the
  records is read before a difference is believed.
- A reason can be a poor one. The person who merges judges it.
- The README also became too long to be read by anyone starting: it is now
  an entry page, with one guide per subject in `docs/`.
