# Evaluating Lintel

Lintel is instructions for agents. Whether an instruction helps is an
empirical question: research on agent context files found that they can
raise cost without raising success. This folder is how a change to a
workflow, an agent or a profile is judged by what agents then produce, not
by how reasonable it reads.

## What it does

`run.py` takes one or two Lintel checkouts and an agent command. For each
checkout and each run it installs that Lintel into a fresh project, lays a
reference task over it (an approved spec and an approved plan), asks the
agent to do the `build` workflow for each task of the plan, and scores the
result with things the agent never saw or cannot influence.

| Score | What it measures |
|---|---|
| `fully_correct`, `hidden_pass_rate` | hidden tests, written from the spec, run against the agent's code |
| `check_passes` | the project's own check command at the end |
| `mutation_score` | operators in the agent's code are changed one at a time; the share of those changes the agent's own tests detect |
| `tests_weakened` | findings of `.lintel/tools/test_guard.py` against the starting commit |
| `tasks_done` | tasks ticked in the plan |
| `agent_failures` | sessions that ended in an error or timed out; a run with any is repeated, not compared |
| `seconds`, `cost_usd` | time, and cost when the agent command reports it |

## Use

```
python evals/run.py --lintel . --agent '<your agent command with {prompt}>' --runs 5
python evals/run.py --lintel ../lintel-main --lintel . --agent '<...>' --runs 10 --out results.json
```

`{prompt}` is replaced by the instruction for one task. The command runs in
the project folder, without a person, so it must be your tool's
non-interactive form with file edits and commands allowed. For example, to
be checked against your tool's own documentation:

- Claude Code: `claude -p {prompt} --output-format json`, with a permission
  mode that lets it edit and run commands;
- Kilo Code: `kilo run --auto {prompt}`.

Run these in a sandbox or a container: an unattended agent with edit and
shell access is exactly what `Agents are constrained` in the lifecycle is
about.

To try the harness itself without any model:

```
python evals/run.py --lintel . --agent "python $PWD/evals/fake_agent.py {prompt}" --runs 1
FAKE_AGENT=weak python evals/run.py --lintel . --agent "python $PWD/evals/fake_agent.py {prompt}" --runs 1
```

The second shows why the scores exist: the weak stand-in passes the
project's check, yet fails a hidden test and kills few mutants.

## With and without the instructions

To ask whether the instructions help at all, compare Lintel with a copy of
itself whose `build` workflow is cut to three lines
(`baselines/minimal/build.md`). Everything else, the check tools included,
stays the same, so a difference comes from the workflow text.

```
git clone . ../lintel-minimal
cp evals/baselines/minimal/build.md ../lintel-minimal/core/workflows/build/SKILL.md
```

`claude_agent.py` runs Claude Code for this, with a fixed model, only the
project's settings, a total spending limit, and the hidden tests out of the
agent's sight; its docstring lists the settings.

With `--keep`, move each kept project out of the temporary folder before the
next run, or the agent can read an earlier solution there.

Results so far: [the `build` instructions, 2026-12-29](results/2026-12-29-build-instructions.md).

Versions before 0.11.0 cannot be compared on this task: its check command
calls `test_guard.py`, which they do not install, so the check always fails.

## Reading the result

Agents vary from one run to the next. Compare means over at least five
runs per version, ten if the difference matters, and treat a difference
smaller than `hidden_spread` as no difference. A change to Lintel is kept
when correctness and mutation score hold or improve and cost does not rise
without a gain.

## The reference task

`reference/ledger/` is an invented project: a small double-entry ledger
library in standard-library Python, with six acceptance criteria, a plan
of four tasks and fifteen hidden tests. It is small on purpose, so that a
comparison costs little. It exercises the `build` workflow on the Feature
track; it does not exercise `frame`, `spec`, `plan`, `review` or a real
stack profile.

To add a task, create `reference/<name>/project/` (what is laid over a
fresh install: `AGENTS.md` with the check command, an approved spec and
plan, a package named `<name>`) and `reference/<name>/hidden/` (unittest
files importing that package).

## Limits

- One small task, one language. A result here says little about a large
  codebase or about the workflows it does not run.
- The mutation score uses a simple built-in mutator (comparison,
  arithmetic and boolean operators, boolean constants), capped at 40
  mutants. It ranks test suites; it is not a substitute for a real
  mutation tool in a project.
- This repository's tests run the harness with the stand-in agent only.
  Runs against a model are paid, started by hand, and kept in `results/`.
