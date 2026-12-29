# 0028: The risk of a change is rated by a script

Date: 2026-12-29
Status: accepted

## Context

Every change gets the same approval. Version 1.0 may let low-risk changes
through more lightly, which needs evidence that "low" means low.

## Decision

- `risk.py` rates a change from the files it touches, tests it weakens and
  its size: `high`, `medium` or `low`, with every reason.
- The level goes in each review record. A reviewer may raise it, never
  lower it. No approval depends on it.
- A project adds its own sensitive paths with the `Human reads` column of
  its architecture page.

## Alternatives considered

- A level given by the reviewing agent: it varies between runs and can be
  talked down by the change it reads.
- Searching the changed lines for words such as `price`: too many false
  alarms to be believed.

## Consequences

- Names are all it sees. Money handled in `utils.py` is rated low unless the
  project marks the path.
- Records from now on show how often a blocking defect hid in a change
  rated low.
