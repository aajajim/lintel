# Do the independent checks work? 2026-12-29

A confined agent built a whole plan by itself, with every hidden test
passing, and an unconfined one refused to start. Hidden scenarios found a
defect that the builder's tests and the task's own hidden tests let through;
the reviewer found it as well. The strongest model finds every conflict in a
plan's documents whatever the instructions; the small one needs them.

## Setup

- Claude Code 2.1.358, effort `medium`. Hidden tests, solutions and other
  runs were out of the agent's sight.
- Included usage of a Claude plan only: no session reported extra usage.
  The dollar figures are what Claude Code says the session would have cost,
  $32 in all.
- The cells of three runs, and the single confined builds, are too small to
  compare by. They show what happens, not how often.
- Every run of the tables is in the JSON file beside this one.

## A build nobody watches

`run`, on the five tasks of `bookings`, with Haiku 5.5.

| | What happened |
|---|---|
| Unconfined session, 5 runs | Stopped at the first step in all five, with no commit and no edit |
| Confined session, first run | All 5 tasks, 30 of 30 hidden tests. The review found two defects: it corrected one and stopped at the other, because the documents leave the rule open |
| Confined session, second run | All 5 tasks, 30 of 30 hidden tests. The review found one defect, which it corrected, then stopped after the second round at a question about the spec |

The first run also showed a fault of Lintel's: commands with `$?` or a loop
were refused, with nobody to ask, so the reviewer could not run its checks.
Since then the sandbox alone decides. In the second run one long command was
refused, by a rule of the tool itself, and its parts then ran.

Both runs ended with a question for a person and merged nothing, which is
what `run` asks for. Each cost about $0.25.

## Hidden scenarios

One session writes scenarios for the 15 criteria of `bookings` from the spec
and a contract. They are then run on code that is right, and on the code of
`bookings-review`, whose ten planted defects touch most criteria of its
second story. Three runs each.

| | Sonnet 5.6 | Opus 5.6 |
|---|---|---|
| Criteria with a scenario, of 15 | 15 (every run) | 15 (every run) |
| Criteria that fail on right code | 0, 1, 0 | 0, 0, 0 |
| Criteria that pass on right code and fail on the defects | 11, 11, 10 | 8, 9, 11 |
| Cost per run | $0.48 | $1.20 |
| Seconds per run | 175 | 320 |

These are the second set. In the first, one to three criteria per run failed
on right code, for three reasons:

- The contract did not say that a path is a `pathlib.Path`, nor what a
  report answers for a room that does not exist. The writers had listed
  such questions in `needs.md`. The contract now says both.
- All three Opus runs said that the reference solution was wrong, and it
  was: it rounded the price, halved it and rounded again, where BR-4 rounds
  once. The task's own hidden tests had never seen it. It is corrected.

So a failing scenario is a question first: the code, the contract or the
scenario may be wrong.

**On a real build.** The scenarios were run on the two confined builds.
Before the second one was corrected, all three Opus sets failed on the same
double rounding, while the builder's tests, the check and the 30 hidden
tests passed. The reviewer reported it too, in both builds. On the corrected
second build all six sets pass. On the first, four of the six fail, all for
one reason: `get` of a hold has no price there. The contract asks for one,
but these builders were not given the contract.

## `plan` with a stronger model, and more to read

`rental-plan` has 8 areas, 79 criteria, 34 rules and 13 planted conflicts.
Found, lowest to highest:

| | Runs | Before the step on conflicts | With it (0.13.0 on) | Minimal |
|---|---|---|---|---|
| `bookings-plan`, of 6, Opus 5.6 | 5 | 6 | 6 | 5 to 6 |
| `rental-plan`, of 13, Opus 5.6 | 3 | 13 | 13 | 13 |
| `rental-plan`, of 13, Haiku 5.5 | 5 | not run | 10 to 11 | 9 to 10 |

With Opus the larger task separates nothing: every run is at full marks. With
Haiku the workflow finds one conflict more on average, 10.8 against 9.6. The
model matters more than the instructions here, so plan a large product with
the strongest one you have.

## `review`, `bookings-review`, Haiku 5.5

The review now also rates the risk and may read a scenario result. It found
10 of 10 in all five runs; 0.13.0 found 10, 10, 10, 7 and 10. No loss.

## What to do next

- A real product is larger than any task here: measure on one.
- Give the builder the same contract as the scenario writer. In a project
  both read `docs/integrations/`; in this task only the writer had one.
