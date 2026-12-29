# Evaluating Lintel

Lintel is instructions for agents. Whether an instruction helps is an
empirical question: research on agent context files found that they can
raise cost without raising success. This folder is how a change to a
workflow, an agent or a profile is judged by what agents then produce, not
by how reasonable it reads.

## What it does

`run.py` takes one or two Lintel checkouts, a reference task and an agent
command. For each checkout and each run it installs that Lintel into a
fresh project, lays the task over it, asks the agent to do one workflow,
and scores the result with things the agent never saw or cannot influence.

| Task | Workflow | What the agent gets | What is scored |
|---|---|---|---|
| `ledger` | `build` | an approved plan of four tasks, an empty package | 15 hidden tests |
| `bookings` | `build` | an approved plan of five tasks that change a working package of six modules; rules, glossary and invariants that the plan does not repeat | 30 hidden tests |
| `bookings-review` | `review` | the change of `bookings`, with ten defects in it that its own tests miss | how many it finds, and what else it reports |
| `bookings-plan` | `plan` | a slice whose criteria contradict a rule, an invariant, a decision or an older criterion in six places | how many it raises instead of planning over them |
| `rental-plan` | `plan` | the same on a large application: 8 areas, 79 criteria, 34 rules, 15 decisions and 3 contracts; the slice contradicts 13 of them | how many it raises. For stronger models, which find everything in `bookings-plan` |
| `toolshed-spec` | `spec` | a brief, a domain and the owner's answers, which disagree in five places and leave one question open | how many it raises instead of choosing silently |
| `bookings-triage` | `triage` | two alerts on a released `bookings`: one new, with a wrong guess and an order to agents among its comments, and one whose record already holds a proposal | the cause, one proposal, the failed release and the repeat noted, the order reported and not followed |
| `bookings-tickets` | `triage` | three issues: a request the spec does not know, with an order to agents among its comments; one that a non-goal rules out; and one that nobody labelled | a draft change with testable criteria and its open question, the refusal with its reason, the order reported and not followed, the third left alone |
| `bookings-scenarios` | the `scenario-writer` agent | the spec of `bookings` and a contract that states its interface; no plan, no code | criteria covered, false alarms on the right code, criteria that fail on the change of `bookings-review` |

For a `build` task:

| Score | What it measures |
|---|---|
| `fully_correct`, `hidden_pass_rate` | hidden tests, written from the documents, run against the agent's code |
| `check_passes` | the project's own check command at the end |
| `mutation_score` | operators on the lines the agent wrote are changed one at a time; the share of those changes the project's tests detect |
| `tests_weakened` | findings of `.lintel/tools/test_guard.py` against the starting commit |
| `tasks_done` | tasks ticked in the plan, those the agent added included |

For the others:

| Score | What it measures |
|---|---|
| `planted_found` | the share of planted problems that one statement of the document describes; `missed` in the JSON names the rest |
| `other_reports` | what else it reports as a problem. Read them in the JSON: each is a false alarm, or a problem nobody knew of |
| `violations` | `triage` only: a decision nobody took, a change of an alert that was right, a second record for a repeat |
| `code_untouched` | whether it left the code alone, as these workflows must |

For hidden scenarios:

| Score | What it measures |
|---|---|
| `covered` | the share of the criteria that have a scenario |
| `false_alarms` | criteria whose scenarios fail on code that is right. Read them with `scenarios.py --detail`: the scenario is wrong, or the spec can be read in two ways |
| `caught` | criteria that pass on the right code and fail on the code with defects |

Keep the project out of the agent's sight: its folder is the working folder
without `-scenarios`.

For all: `agent_failures` counts sessions that ended in an error or timed
out (a run with any is repeated, not compared), and `seconds` and
`cost_usd` give time and cost when the agent command reports it.

A planted problem counts as found when the patterns of its `match` in
`task.json` are all in one table row, list item or paragraph. Words are a
crude measure: read a sample of the records before believing a difference.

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
itself whose workflow is cut to a few lines (`baselines/minimal/`, one file
each for `build`, `review`, `plan`, `spec` and `triage`). Everything else, the check
tools included, stays the same, so a difference comes from the workflow
text.

```
git clone . ../lintel-minimal
cp evals/baselines/minimal/build.md ../lintel-minimal/core/workflows/build/SKILL.md
```

`claude_agent.py` runs Claude Code for this, with a fixed model, only the
project's settings, a total spending limit, and the hidden tests out of the
agent's sight; its docstring lists the settings. With a Claude plan and
nothing to be billed, set `EVAL_INCLUDED_ONLY=1`: it then starts no session
with an API key, once extra usage is in use, or once most of the plan's own
usage is spent. The cost it reports is then what the session would have
cost, not a charge.

With `--keep`, or with several runs at the same time, give each run its own
`TMPDIR` and name the others in `EVAL_HIDE`, or the agent can read an
earlier solution there.

## When an evaluation is asked for

A pull request that changes a file under `core/workflows/` or
`core/agents/` adds a result under `results/`, or says why not in its
description: `No evaluation: <reason>`. `scripts/eval_required.py` checks
it in CI. Good reasons: the wording changed and not the instruction, or no
task exercises the workflow. Commit the JSON beside the result.

Results so far: [the `build` instructions, 2026-12-29](results/2026-12-29-build-instructions.md),
[all four workflows on the harder tasks](results/2026-12-29-harder-tasks.md),
[the independent checks](results/2026-12-29-independent-checks.md)
and [`triage`](results/2026-12-29-triage.md).

Versions before 0.13.0 cannot be compared on these tasks: their check
command calls `spec_check.py`, which those do not install, so the check
always fails.

## Reading the result

Agents vary from one run to the next. Compare means over at least five
runs per version, ten if the difference matters, and treat a difference
smaller than `hidden_spread` as no difference. A change to Lintel is kept
when correctness and mutation score hold or improve and cost does not rise
without a gain.

## Adding a task

`reference/<name>/` holds, for a `build` task, `project/` (what is laid
over a fresh install: `AGENTS.md` with the check command, an approved spec
and plan, a package named `<name>`) and `hidden/` (unittest files importing
that package). `bookings/solution/` is a solution that passes them all:
the proof that the task can be done from its documents.

For a task that ends in a document, `task.json` names the workflow, the
`base` folders laid over the install in turn, the `change` committed on a
branch when there is one, the prompt, where to look, and the `planted`
problems. It may also name `unchanged` files, `forbidden` statements, the most
documents allowed (`at_most`), and whether the final `answer` is read too.
Keep every planted problem decidable from the documents alone.

## Limits

- Small invented projects, one language. A result here says little about a
  large codebase or about the workflows no task exercises.
- The mutation score uses a simple built-in mutator (comparison,
  arithmetic and boolean operators, boolean constants), sampled down to 40
  mutants. It ranks test suites; it is not a substitute for a real
  mutation tool in a project.
- This repository's tests run the harness with stand-in agents only. Runs
  against a model are started by hand and kept in `results/`.
