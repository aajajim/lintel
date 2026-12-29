# AGENTS.md

This repository is Lintel itself, the framework, not a project that uses
it.

## Commands

- Run the tests: `python -m unittest discover -s tests -v`
- Regenerate the README diagrams: `python scripts/make_overview.py`
- List profiles: `python scripts/install.py --list`
- Verify that a version can be released: `python scripts/release.py`; a
  person pushes the tag (see "Releasing a version" in `docs/developing-lintel.md`)
- Try the installer: `python scripts/install.py <empty-dir> --profiles <ids>`

## Where things are

- `core/lifecycle.md`: stages, tracks, standing rules, how profiles hook in.
- `core/workflows/<name>/SKILL.md`: one workflow each.
- `core/agents/<name>.md`: one agent each, with an `access` level.
- `core/templates/`: files created once in a project; those under
  `on-demand/` go to `.lintel/templates/` for a workflow to copy.
- `core/tools/`: scripts installed in every project under `.lintel/tools/`,
  standard library only: `check.py`, `status.py`, `docs_check.py`,
  `spec_check.py`, `test_guard.py`, `stop_check.py`, `change_size.py`,
  `ready.py`, `screens.py`, `uat_book.py` and `uat_results.py`.
- Lintel's own scripts are documented to the standard the Python profile
  sets; a test runs `py_docs.py` over them.
- `profiles/`: stack, rigor, delivery and pattern profiles.
- `docs/`: guides for people who use the framework, one per subject;
  `README.md` lists them.
- `design/decisions/`: why the framework itself is the way it is.
- `scripts/start.py`: asks what a project needs, then calls the two below.
- `scripts/install.py`: installs, adds, removes, updates; translates agents
  per tool and writes each tool's enforced settings.
- `starters/`: working projects copied by `scripts/new_project.py`. Try a
  change on a fresh copy: create one, then run its `tools/check.py --full`
  and `tools/rehearse.py`, or `tools/deploy.py` for the company starter, as `.github/workflows/starter.yml` does.
- `evals/`: reference tasks and a runner to compare two versions of
  Lintel by what agents produce under each.

## Rules

- The core stays generic. Nothing specific to a stack, a business domain or
  one project goes in `core/`. Stack and rigor specifics go in a profile.
  Nothing from any real project goes in this repository at all: no brief,
  spec, plan or manifest of a project that uses the framework. A project
  used to try the framework lives in its own repository. A test fails if
  such a file appears here. The two exceptions are invented: the reference
  tasks under `evals/reference/`, which exist to be done by an agent, and
  the starters, which hold no brief, spec or plan.
- In a project, everything the framework owns goes under `.lintel/` or
  in the tool folders, never in the project's `docs/`.
- A design choice about the framework gets a record in `design/decisions/`.
- A change of behaviour for some projects only is a profile hook
  (`At <stage>`), not a condition in a core workflow.
- Core files and profiles stay tool-neutral. Tool-specific syntax lives only
  in `scripts/install.py`.
- Every change to the lifecycle, a workflow, an agent, a template, a
  profile or the installer updates `README.md`, or the guide in `docs/`
  that covers it, in the same change. The README stays a short entry page;
  a detail goes in a guide.
- A change to a workflow or an agent is evaluated (`evals/README.md`), or
  its pull request says why not in a line `No evaluation: <reason>`.
- If the change alters what a diagram shows, edit
  `scripts/make_overview.py` and regenerate the files in `assets/` in the
  same change. One figure carries one idea; add a figure instead of
  crowding one. Never edit an SVG by hand. A test fails if one is stale.
- Keep workflows short. A rule that can be a check belongs in a check.
- Run the tests before saying a change is done, and show the output.
- A change of direction for the framework itself follows its own rule:
  brief first, then what it affects, then the build.
