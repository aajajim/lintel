# Installing and updating

How to put Lintel in a project, what it owns there, and how to update it.

Get Lintel (Python 3.10 or later, no dependency to install):

```
git clone https://github.com/aajajim/lintel.git
cd lintel
```

See what can be selected:

```
python scripts/install.py --list
```

Install with a selection:

```
python scripts/install.py <project> --profiles frontend/angular,backend/python-fastapi,database/postgresql,storage/s3,auth/oidc,rigor/standard
```

`python scripts/start.py <project>` does this from your answers to a few
questions: see [Setting up a project](setting-up.md). `install.py` is what it
runs, and what you use for one change.

Run it in a terminal without `--profiles` and it asks, slot by slot. Later:

```
python scripts/install.py <project> --add pattern/outbox      add a profile; where only one is
                                                              allowed, it replaces the current one
python scripts/install.py <project> --remove pattern/outbox   remove one
python scripts/install.py <project> --model build=<model>     the model of the agents that build (or review=)
python scripts/install.py <project>                           update to this version of the framework
```

The selection is recorded in `.lintel/manifest.json` in the project.

## Start from a working pipeline

For a new Python service, begin with a project that already passes its checks,
deploys and rolls back:

```
python scripts/new_project.py ../my-shop
```

It copies the starter `python-fastapi-postgresql` (`--list` shows the others), installs Lintel with
`backend/python-fastapi` and `database/postgresql`, and creates a git
repository. You get a small FastAPI service on PostgreSQL, the check command
in a pre-commit hook, CI on GitHub Actions, and a script that deploys to one
Linux machine with Docker and rolls back. It refuses a build without a signed
record, and can let a few callers try a version first. CI rehearses a deployment, a
rollback and a failed deployment on every push, with no hosting account.
Deployment to a real staging machine stays off until you follow the steps in
the project's README. Then `/frame`, `/domain` and `/spec` as usual;
`/skeleton` keeps what works and finishes the rest. For any other stack,
install Lintel as above and `/skeleton` builds the pipeline.

## What belongs to whom in a project

```
my-project/
  docs/              the project's, and only the project's
    brief.md  domain/  spec.md (or spec/)  decisions/  integrations/
    architecture.md  plans/  reviews/  changes/  releases/  outcomes/
    lessons.md  test-changes.md
  AGENTS.md  README.md          the project's
  .claude/settings.json         the project's; Lintel writes it once and
  kilo.jsonc                    then only checks that its rules are there
  .lintel/           the framework's; never edited by hand
    manifest.json    installed profiles, version, every owned file with its
                     sha256, and the rules required in the tool settings
    lifecycle.md  catalogue.md  profiles/  templates/  tool-settings/
    LICENSE          Lintel's MIT licence, which travels with the vendored files
    tools/           check.py, docs_check.py, spec_check.py, test_guard.py, stop_check.py,
                     change_size.py, risk.py, approval.py, confined.py, scenarios.py, status.py, ready.py,
                     and the scripts profiles provide
  status.html        written by status.py; keep it out of git
  .claude/  .agents/  .kilo/    workflows and agents, where each tool reads them
```

| | Owned by the framework | Owned by the project |
|---|---|---|
| Where | `.lintel/`, and the workflows and agents it placed in the tool folders | everything else: all of `docs/`, `AGENTS.md`, the tool settings files, the code |
| On each installer run | replaced | never overwritten, never deleted |
| How to change it | change the profile selection with `/reprofile` | edit it, through the workflows |
| How it is verified | `.lintel/tools/check.py`: missing or edited by hand fails | by the project's own checks; for the tool settings, `check.py` reports a required rule that is missing |

Nothing the framework owns is ever written into `docs/`. Files created
there from templates (`architecture.md`, `lessons.md`, `test-changes.md`,
and those a profile contributes) are starting points and are the project's
from then on.

Commit `.lintel/` with the project, so that an agent or a CI job has the
exact version the project was built with. Every project carries its own
check, which needs Python 3.10 or later and nothing else, not even a copy
of Lintel:

```
python .lintel/tools/check.py
```

It reads the manifest and prints one line per owned file that is missing
or was edited by hand, and one per rule missing from a tool's settings
file, then exits with an error. From a Lintel checkout,
`python scripts/install.py <project> --check` also reports files that are
out of date against that version. Both change nothing.

## Tools: Claude Code and Kilo Code

Choose with `--tools claude,kilo` (the default is both). Workflows are
invoked by name, for example `/frame` or `/plan`. Agents are written once
in a tool-neutral form with an `access` level, and the installer
translates that into each tool's own syntax.

| | Claude Code | Kilo Code |
|---|---|---|
| Workflows | `.claude/skills/` | `.agents/skills/` |
| Agents | `.claude/agents/` | `.kilo/agents/` |
| Settings file, written once | `.claude/settings.json` | `kilo.jsonc` |
| Edits to `.lintel/` | refused | refused |
| Reading `.env`, `.env.local`, `secrets/` | refused | refused |
| CI configuration, and the settings file itself | a person is asked | a person is asked |
| A commit that skips the hooks | refused | refused |
| A shell command | the tool's own rules | a person is asked, except for a short list: reading git, committing, the check command and Lintel's tools |
| An agent finishing while uncommitted code fails `check` | held back by a stop hook running `stop_check.py` | not covered; the pre-commit hook holds at the commit |
| The same rules for shell commands | in a session opened with `confined.py start` | in a session opened with `confined.py start` |
| Work nobody watches | the tool's own sandbox, set up by `confined.py start` | a container, set up by `confined.py start --container` |

The pre-commit hook, `check --full` in CI, review and the merge approval
are the same whatever the tool. If a settings file already exists when
Lintel is installed, it is left alone, the installer lists the rules it
lacks, and `check.py` fails until they are merged from
`.lintel/tool-settings/`.

## Updating a project from an earlier version

1. In your Lintel checkout: `git pull`.
2. In the project, start from a clean working tree, then run
   `python <lintel>/scripts/install.py <project>` with no option.
3. Read what it prints. New project files are created from templates
   (`docs/architecture.md`, `docs/lessons.md`, `docs/test-changes.md`, the
   tool settings files). For a settings file that already existed, it
   lists the rules to merge from `.lintel/tool-settings/`.
4. Add `python .lintel/tools/test_guard.py`, `docs_check.py` and
   `spec_check.py` from the same folder to the check command, and the two
   new command lines to `AGENTS.md` (the template shows them).
5. Add `.worktrees/` to `.gitignore`: parallel builders work there.
6. Run `python .lintel/tools/check.py`, then commit.

Checks that are new for existing code (strict typing, documentation
linters, a mutation threshold) will report what earlier versions accepted.
Plan them as gaps with `/reprofile` or `/tidy`; do not switch a check off.
