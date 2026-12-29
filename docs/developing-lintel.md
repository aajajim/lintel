# Developing Lintel

For people who change Lintel itself.

## Layout of this repository

```
core/
  lifecycle.md            stages, tracks, standing rules, what is enforced
  workflows/              one folder per workflow, each a SKILL.md
    frame/  domain/  spec/  screens/  try/  integrate/  skeleton/
    plan/  build/  run/  review/  retro/  ship/  measure/  triage/
    fix/  tidy/  decide/  handoff/  amend/  reprofile/  adopt/
  agents/                 builder, reviewer, security-reviewer, ux-verifier,
                          scenario-writer
  templates/              files created once in a project; on-demand/ ones
                          go to .lintel/templates/ for a workflow to copy
  tools/                  check.py, docs_check.py, spec_check.py, test_guard.py, stop_check.py,
                          change_size.py, risk.py, approval.py, confined.py, scenarios.py,
                          alerts.py, cost.py, status.py, ready.py, screens.py, uat_book.py, uat_results.py: installed in every project
profiles/
  stack/<slot>/<name>/    profile.json, PROFILE.md
  rigor/<name>/           a profile may add workflows/, agents/,
  delivery/<name>/        templates/ (created once in the project)
  pattern/<name>/         and tools/ (installed under .lintel/tools/)
docs/                     guides for people who use the framework
  creating-a-profile.md   how to write a profile
  architecture-example.md a filled-in architecture page
starters/
  <name>/                 starter.json, and project/: files copied once into a
                          new project, with its CI, deployment and rollback;
                          `from` in starter.json takes files of another starter;
                          with/<slot>-<profile>/ holds the code of a profile it does
                          not need itself: files/ to add, changes.patch for its own
evals/
  run.py  fake_agent.py   compare two versions of Lintel by what agents produce
  claude_agent.py         runs Claude Code for it, with a spending limit
  reference/<task>/       the reference tasks, with hidden tests or planted problems
  baselines/  results/    versions to compare against; what was found
design/
  decisions/              why the framework itself is the way it is
scripts/
  install.py              installs, adds, removes, updates; writes each
                          tool's agents and settings
  start.py                asks what a project needs, then installs or creates it
  new_project.py          creates a project from a starter
  starter_part.py         saves a change to a part under with/, from a project
  make_overview.py        regenerates the diagrams in assets/
  release.py              verifies that a version can be released
  eval_required.py        asks for an evaluation when a workflow or agent changes
tests/
  test_install.py         installer, shipped files and project tools
  test_start.py           the guided setup and the check of a machine
  test_screens.py         the screens drawn before the code, and the test book of a plan
  test_release.py         the release verification
  test_evals.py           the evaluation harness, its tasks, and when one is asked for
  test_independent_checks.py  confined sessions, hidden scenarios, the risk of a change
  real_tools.py           the real coding tools against Lintel's settings; run on its own
  test_upgrade.py         projects made with each released version, updated to this one
  test_build_records.py   the signed record rigor/regulated asks of each release
  test_starter.py         starters, creating a project from one, alerts to issues,
                          the queue for triage, merges under light approval
  cluster/                what a plain Kubernetes needs to stand in for OpenShift,
                          with a database and a file storage
  test_approval.py        when the pipeline may merge without waiting for a person
  test_stability.py       what docs/stability.md promises, against stable.json
  test_production.py      service targets, alert records, delivery figures, cost
.github/workflows/
  tests.yml  release.yml  the tests on each pull request; a release per tag
  starter.yml             a fresh project from each starter, deployed and rolled back
assets/
  *.svg                   generated diagrams; do not edit by hand
AGENTS.md                 rules for working on Lintel itself
```

## Evaluating Lintel itself

Lintel is instructions for agents, and whether an instruction helps is a
question of measurement. `evals/` holds reference tasks and a runner:

```
python evals/run.py --lintel ../lintel-main --lintel . --task bookings --agent '<your agent command with {prompt}>' --runs 5
```

For each version it installs Lintel into a fresh project, has the agent do
one workflow, and scores the result with what the agent never saw: hidden
tests for `/build`, planted defects for `/review`, planted contradictions
for `/plan` and `/spec`; and time and cost for all of them.
[evals/README.md](../evals/README.md) has the tasks, their use and limits.

A pull request that changes a workflow or an agent needs a result under
`evals/results/`, or a line `No evaluation: <reason>` in its description.
The `Evaluated` job in CI fails without one.

## Development

```
python -m unittest discover -s tests -v
```

The tests install the framework into temporary folders in several
combinations and for each tool; check every shipped profile, workflow and
agent for a valid format; run each project tool on real cases (`check.py`
against hand edits, deletions and tool settings with a rule removed;
`docs_check.py` on documents that are true and on ones that have drifted;
`spec_check.py` on documents that agree and on each way they can disagree;
`test_guard.py` on deleted, skipped and weakened tests, declared and not;
`change_size.py` on logic, comment-only and test-only changes; the Python
profile's `py_docs.py` on documented and undocumented code;
`stop_check.py` on clean, failing and documents-only working trees;
`status.py` on a sample project, comparing its counts); run the evaluation
harness end to end with a stand-in agent; exercise the acceptance test
book; fail if a diagram is out of date; and fail if one of Lintel's own
scripts is not documented to the standard the Python profile sets.

`tests/real_tools.py` is separate. It has the real Claude Code and Kilo Code
try what the settings forbid, driven by a stand-in model
(`stand_in_model.py`), so it needs neither an account nor money. On Linux,
with `bubblewrap`, `socat` and both tools installed:

```
python -m unittest tests.real_tools -v
```

Run it when the settings, `confined.py` or the version of a tool changes.
CI runs it in the job `Real tools`, at the versions fixed there.

GitHub Actions runs them on every pull request and on `main`, with the
oldest supported Python and the newest. `test_upgrade.py` needs the whole
history, so a shallow clone fails it. `Tests passed` is the check to
require on `main`.

### Releasing a version

1. In a pull request, add the version before to `RELEASED` in
   `tests/test_upgrade.py`, with its commit on `main`, and set `FRAMEWORK_VERSION` in `scripts/install.py`, the
   status line of `README.md`, and a dated section in `CHANGELOG.md`.
   `python scripts/release.py` says whether the three agree.
2. Once it is merged and `main` is green, tag that commit:

   ```
   git switch main && git pull
   python scripts/release.py
   git tag -a vX.Y.Z -m "Lintel X.Y.Z"
   git push origin vX.Y.Z
   ```

The tag starts the release workflow, which runs the tests again, refuses a
tag that is not on `main` or does not match the version, and publishes a
GitHub release with that version's section of the changelog.
