# Do the `build` instructions help? 2026-12-29

On this task they did not make the code more correct or the tests stronger.
They did keep the documents and docstrings complete, for about half as much
again in cost and time.

## Setup

- Versions: Lintel 0.11.2 (`9119cab`), and the same commit with its `build`
  workflow replaced by `evals/baselines/minimal/build.md`, three lines.
- Task `ledger`, four sessions per run, five runs per version, the versions
  taking turns.
- Claude Code 2.1.358, model `claude-sonnet-5-6`, effort `medium`, through
  `evals/claude_agent.py`. Hidden tests and other runs were out of the
  agent's sight.
- No session failed. The ten runs cost $6.04 as Claude Code reports it, plus
  $1.22 for one trial per version. The trials are left out: finished
  solutions from earlier runs were still in the temporary folder, where the
  agent could have read them.

## Scores

Mean over five runs, lowest and highest in brackets. Every run is in the
JSON file beside this one.

| | Minimal | Lintel 0.11.2 |
|---|---|---|
| Hidden tests passed, of 15 | 15 (every run) | 15 (every run) |
| Project check passes | 5 of 5 | 5 of 5 |
| Runs with weakened tests | 0 | 0 |
| Mutation score | 0.902 (0.846 to 0.929) | 0.897 (0.833 to 0.929) |
| Cost per run | $0.487 (0.454 to 0.527) | $0.720 (0.661 to 0.740) |
| Seconds per run | 97 (91 to 104) | 142 (133 to 152) |

Cost is 48% higher and time 46% higher with the instructions, and the
ranges do not overlap. The mutation scores differ by less than the spread
between runs, so that is no difference.

## What the extra cost bought

Counted afterwards on the finished projects, not by `run.py`:

| | Minimal | Lintel 0.11.2 |
|---|---|---|
| Gaps found by `py_docs.py` in `ledger/`, per run | 10 to 11 | 0 |
| Runs that updated `docs/architecture.md` | 0 of 5 | 5 of 5 |
| Lines in `ledger/`, mean | 115 | 183 |
| Lines in `tests/`, mean | 159 | 211 |
| Test functions, mean | 13.0 | 14.2 |

These are what the workflow asks for, so they show that it is followed, not
that the result is worth more. Both versions put the criterion's identifier
in every test name and in every commit message, without the minimal one
being told to in its `build` workflow.

## Conclusions

1. For a small, well-specified task with this model, the correctness rules
   of `build` (test first, assert the outcome, failure path) add nothing
   that these scores can see. The approved spec and plan, the check command
   and `AGENTS.md` were the same in both versions and may be doing that work.
2. The documentation rules are followed reliably, and are the visible gain.
3. This is not a reason to remove anything yet. Every run got full marks on
   the hidden tests, so the task cannot show an improvement in correctness
   even if there is one.

## What to do next

Add a harder reference task, one where the minimal version fails some hidden
tests, and repeat this comparison before trimming `build`.

## Limits

One small task, one language, one model, five runs. Only the text of the
`build` workflow was removed: this says nothing about Lintel as a whole
against no Lintel, nor about the other workflows. The value of the documents
to a later session was not measured.
