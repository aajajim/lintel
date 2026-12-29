# Which instructions help? 2026-12-29

On these tasks none of the workflows made the result more correct than a
few-line version of it, with one exception found and fixed here. A `build`
workflow a third shorter does as well as the long one, keeps the link from
criterion to test that the long one lost, and `plan` now raises a conflict
it used to pass over.

## Setup

- Versions. **Before**: this version's tools with the longer `build` of
  0.12.0 and the `plan` that this change started from. **This version**: the
  shortened `build` and the new step 5 of `plan`. **Minimal**: the workflow
  under test replaced by the file of the same name in
  `evals/baselines/minimal/`. Everything else is the same.
- Claude Code 2.1.358, effort `medium`, through `evals/claude_agent.py`,
  five runs per cell. Hidden tests, solutions and other runs were out of the
  agent's sight. No session failed.
- Included usage of a Claude plan only: no session reported extra usage. The
  dollar figures are what Claude Code says the session would have cost.
- `review` and `spec` were not compared with an earlier text: their change
  is the exit check that `spec_check.py` replaces.

## `build`, on `bookings`: 30 hidden tests

Mean over five runs, lowest and highest in brackets.

| | Before | This version | Minimal |
|---|---|---|---|
| **Sonnet 5.6**: hidden tests passed | 30 (every run) | 30 (every run) | 30 (every run) |
| Cost per run | $1.39 (1.35 to 1.46) | $1.31 (1.24 to 1.41) | $1.11 (1.02 to 1.17) |
| Seconds per run | 345 (282 to 429) | 279 (259 to 299) | 230 (212 to 247) |
| **Haiku 5.5**: hidden tests passed | 28.8 (28 to 30) | 29.4 (29 to 30) | 28.8 (27 to 30) |
| Cost per run | $0.123 (0.112 to 0.135) | $0.122 (0.112 to 0.130) | $0.105 (0.099 to 0.112) |
| Seconds per run | 397 (365 to 436) | 403 (371 to 424) | 348 (333 to 363) |

The project's check passed in all 30 runs, no test was weakened, and the
mutation score was 0.99 or more in every cell. The differences on Haiku are
smaller than the spread between runs: no difference.

Counted afterwards on the finished projects, both models together:

| | Before | This version | Minimal |
|---|---|---|---|
| Runs in which every new criterion names its test (`Proved by:`) | 0 of 10 | 10 of 10 | 1 of 10 |
| Words left under Progress in the plan, mean, Sonnet and Haiku | 542 and 1113 | 141 and 184 | 125 and 2 |
| Runs with a gap in the documentation of the code | 0 of 10 | 1 of 10 | 0 of 10 |

## `review`, `plan`, `spec`: planted problems, Haiku 5.5

| | Before | This version | Minimal |
|---|---|---|---|
| `review`: found, of 10 | not run | 9.8 | 9.6 |
| `spec`: found, of 6 | not run | 6 | 6 |
| `plan`: found, of 6 | 5 (every run) | 5.6 (5 to 6) | 5 (every run) |
| Cost per run: `review`, `spec`, `plan` | `plan` $0.025 | $0.035, $0.023, $0.027 | $0.022, $0.015, $0.018 |

The conflict that `plan` missed in all ten runs without the new step: a
criterion has the office cancel members' bookings, and a business rule says
nobody but the member cancels one. The plans built it without a word. With
the step, three of five raised it.

## Conclusions

1. The harder `build` task does not separate good instructions from weak
   ones by correctness. The documents and the checks, equal in every
   version, are enough for these models. The aim set for this task was not
   reached.
2. What `build` adds is traceability and short notes, and the shorter text
   delivers them better. It costs about a fifth more than three lines.
3. The new step in `plan` is the first instruction shown to find something
   that is otherwise missed. Three of five is a sign, not a proof.
4. `review` and `spec` cost about half as much again as a few lines, for no
   gain seen here. They are not cut yet: both tasks are close to full marks,
   so they cannot show a loss either.

## Limits

Small invented projects with unusually good documents, one language, two
models, five runs. The harness author also wrote the instructions, and the
step in `plan` was written after seeing the miss it is scored on; a
conflict of another kind may not benefit. Planted problems are recognised
by patterns; the matches of four `review` records from earlier trials were
read by hand and were right.
