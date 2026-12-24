# Lintel

**The beam that carries your AI-built code.**

A lintel is the beam above an opening that carries the load of the wall. In
a building nobody notices it; without it the wall comes down. Lintel does
that job for software built with AI coding agents: a small kit you install
into a project so the agents work inside a harness, with written intent
going in, mechanical checks coming out, and everything worth remembering
stored in the repository.

The core is the same for every project. What differs between projects (the
technical stack, how strict the checks are, how work reaches production,
optional data patterns) comes from profiles you choose at installation.

![The eight stages of the lifecycle, from Frame to Evolve, each with the artifact it produces, and the loop back to Spec for each new change](assets/lifecycle.svg)

Status: version 0.10.0, an early release tested on small projects only.

## How it works, in five pictures

1. **A lifecycle of eight stages** (above). Each stage leaves one artifact
   in the repository and has one exit check. See [Use](#use).
2. **A daily loop** that runs without you between three approvals. See
   [the daily loop](#the-daily-loop).
3. **Profiles** that adapt the same core to a stack, a level of rigor and a
   way of delivering. See [Profiles](#profiles).
4. **A staged release path** for projects with a production to protect. See
   [Staged releases](#staged-releases-dev-uat-prod).
5. **A status page** built from the project's own files, to follow a build
   while it runs. See [Seeing where the project stands](#seeing-where-the-project-stands).

## Principles

1. **Thin core.** Agents get only what they cannot infer from the repo.
2. **Enforce, don't ask.** A rule that must always hold is a linter, test, hook
   or CI check, never a sentence in a prompt.
3. **Proportionate.** Three tracks (Quick, Feature, Product) decide how much
   ceremony a piece of work gets.
4. **Generic core, selectable profiles.** Nothing specific to a stack, a
   business domain or one project lives in the core. Stack and rigor come
   from profiles; a project's own vocabulary, rules and integrations are
   written into that project's repository.
5. **Tool-neutral.** The core is plain Markdown in the Agent Skills format plus
   scripts. Adapters only decide where files are copied.
6. **Memory lives in files.** Brief, domain, spec, decisions and plans are in
   `docs/`; sessions are short and disposable.

## Install into a project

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

Run it in a terminal without `--profiles` and it asks, slot by slot. Later:

```
python scripts/install.py <project> --add pattern/outbox      add a profile; where only one is
                                                              allowed, it replaces the current one
python scripts/install.py <project> --remove pattern/outbox   remove one
python scripts/install.py <project>                           update to this version of the framework
```

The selection is recorded in `.lintel/manifest.json` in the project.

### What belongs to whom in a project

```
my-project/
  docs/              the project's, and only the project's
    brief.md  domain/  spec.md (or spec/)  decisions/
    plans/  changes/  integrations/  releases/
  AGENTS.md          the project's
  .lintel/           the framework's; never edited by hand
    manifest.json    installed profiles, version, every owned file with its sha256
    lifecycle.md  catalogue.md  profiles/  templates/
    LICENSE          Lintel's MIT licence, which travels with the vendored files
    tools/           check.py, status.py, docs_check.py, and the scripts profiles provide
  status.html        written by status.py; keep it out of git
  .claude/  .agents/  .kilo/    workflows and agents, where each tool reads them
```

| | Owned by the framework | Owned by the project |
|---|---|---|
| Where | `.lintel/`, and the workflows and agents it placed in the tool folders | everything else: all of `docs/`, `AGENTS.md`, the code |
| On each installer run | replaced | never overwritten, never deleted |
| How to change it | change the profile selection with `/reprofile` | edit it, through the workflows |
| How it is verified | `.lintel/tools/check.py`: missing or edited by hand fails | by the project's own checks |

Nothing the framework owns is ever written into `docs/`. Files a profile
contributes to the project, such as `docs/environments.md` or
`docs/compliance/`, are created once as starting points and are the
project's from then on.

Commit `.lintel/` with the project, so that an agent or a CI job has the
exact version the project was built with. Every project carries its own
check, which needs Python 3.10 or later and nothing else, not even a copy
of Lintel:

```
python .lintel/tools/check.py
```

It reads the manifest, which records a sha256 of every file the framework
owns (the workflows and agents in the tool folders included), and prints
one line per owned file that is missing or was edited by hand, then exits
with an error. Project files are never looked at. Put it in the project's
check command and in CI; the `skeleton` and `adopt` workflows do. A
manifest written before 0.7.0 has no hashes: the check says so, and one
run of the installer fixes it.

From a Lintel checkout, the full check also reports files that are out of
date against that version of Lintel:

```
python scripts/install.py <project> --check
```

Both change nothing. A file that already exists where the framework would
put one of its own, and that the framework did not create, is left alone,
reported by the installer, and not owned by the framework.

### Tools

| Tool        | Workflows go to   | Agents go to      |
|-------------|-------------------|-------------------|
| Claude Code | `.claude/skills/` | `.claude/agents/` |
| Kilo Code   | `.agents/skills/` | `.kilo/agents/`   |

Choose with `--tools claude,kilo` (the default is both). Workflows are
invoked by name, for example `/frame` or `/plan`. Agents are written once in
a tool-neutral form with an `access` level, and the installer translates
that into each tool's own permission syntax. For wide read-only searches the
workflows rely on each tool's built-in exploration agent.

## Profiles

![Five kinds of profile: stack, one per slot; rigor, one; delivery, one; data patterns, per entity; domain, optional](assets/profiles.svg)

| Kind | How many | Shipped |
|---|---|---|
| **Stack**, by slot | one per slot, each slot optional | `frontend/react-ts`, `frontend/angular`, `backend/python-fastapi`, `database/postgresql`, `database/oracle`, `database/sqlite`, `storage/s3`, `auth/oidc`, `reporting/power-bi` |
| **Rigor** | exactly one | `rigor/standard` (default), `rigor/regulated` |
| **Delivery** | exactly one | `delivery/continuous` (default), `delivery/staged-release` |
| **Data pattern** | any number, added when the spec calls for them | `pattern/bitemporal`, `pattern/append-only`, `pattern/outbox`, `pattern/row-level-security`, `pattern/dynamic-fields` |
| **Domain** | any number | none shipped; the kind exists so a shared vocabulary can be packaged |

A stack profile brings its conventions, its folder structure and its list of
checks. Each check says from which rigor level it is required, and whether
it needs the network (see [the check command](#the-check-command-two-levels)).

The Python back-end profile requires strict typing (mypy `--strict`) from
`rigor/standard`, and sets an object model: classes for domain entities and
values, for services and for adapters, each adapter behind a protocol and
handed to its service in one wiring module; stateless calculations stay
functions.

`rigor/regulated` adds: strict typing in every stack, full documentation in the code (private members, arguments, returns, errors),
blocking CI, architecture rules verified automatically, architecture
decisions recorded before the code that depends on them, every built
acceptance criterion traced to its tests by a `Proved by:` line, a data
classification register, a named human approval recorded before each
release, and an audit trail of agent actions as commit trailers checked in
CI. It also adds the `compliance` workflow.

`delivery/staged-release` is for a project that has grown: production keeps
running on the last accepted release while development continues in DEV.
Finished changes are grouped into a release, packaged once for UAT, tested
by users, signed off, and the same package is promoted to PROD. It adds the
`release`, `accept` and `hotfix` workflows, a release record, and two
scripts for the acceptance test book (see below). Schema and contract
changes must keep the previous release working, so a rollback never needs
the data to be rolled back.

### Profiles change as the project grows

The selection is not fixed at the start. A typical path: begin locally with
`delivery/continuous` and `rigor/standard`; after the first release, move
to `delivery/staged-release` so production is protected; add a data pattern
the day an entity needs it. Each change goes through the `/reprofile`
workflow: it records the decision, runs the installer, applies the new
profile's `When adopted` section (for staged delivery: tag the production
baseline, create UAT, remove other ways of reaching production), and writes
a plan for whatever in the existing project does not yet match.

Data patterns are never a start-up setting. They are decided entity by
entity while the spec is written, several may coexist in one project for
different needs, and the spec's `Data patterns` table records which entity
uses which pattern and why. Review checks the code against that table.

Profiles hook into the workflows through sections named `At <stage>` in
their document: every workflow applies the matching section of every
installed profile. That is how a profile changes behaviour without the core
knowing about it.

To write your own, see [docs/creating-a-profile.md](docs/creating-a-profile.md).
A profile is a folder; it can live in its own repository, carry its own
version, and be used with `--profile-dir`.

## Use

How much of this a piece of work needs depends on its track:

| Track | Use when | Stages used |
|---|---|---|
| Quick | the diff fits in one sentence | build only |
| Feature | several files, behaviour is understood | plan, build, review |
| Product | a new system or a major extension | all eight |

New project, in order, each in a fresh session:

1. `/frame` turns an idea into `docs/brief.md`.
2. `/domain` captures the business: glossary, business rules, invariants
   that must never be broken, actors and roles, in `docs/domain/`. Agents
   read the invariants and the glossary at the start of every session.
3. `/spec` turns brief and domain into the spec: `docs/spec.md`, or
   `docs/spec/` for a spec split by area (see below).
4. `/integrate`, once per external system, writes its contract: interface,
   mapping, error handling, idempotency, reconciliation.
5. `/skeleton` builds the deployable empty shell with every check of the
   installed profiles wired, before any feature.

### The spec: one file, or one folder by area

A small project keeps one `docs/spec.md`, with acceptance criteria
numbered `AC-1`, `AC-2`. A large one splits it into `docs/spec/`: one file
per functional area and an index, `docs/spec/README.md`, that lists each
area, its file and its criterion prefix, and holds what all areas share
(roles, data patterns, security, quality, boundaries, slices). Criteria
are then numbered per area, `AC-<AREA>-1`, with a prefix of 2 to 8 capital
letters declared in the index. Split when one file would pass about 500
lines or the product has clearly separate areas. The `spec` workflow
creates the folder from templates installed in `.lintel/templates/`; it is
never created by default.

Identifiers are never renumbered or reused, and a spec that is split later
keeps its `AC-n` identifiers. A criterion may carry a `Proved by:` line
naming the tests that prove it:

```
- AC-AUTH-3: WHEN a session has been idle for 30 minutes THE SYSTEM SHALL ask to sign in again
  Proved by: tests/auth/test_session.py::test_ac_auth_3_idle_timeout
```

The line is mandatory in a spec written from an existing codebase by
`/adopt`, where `Proved by: none` marks behaviour no test pins down yet;
such a criterion gets a characterisation test before its area is changed.

### The daily loop

![The daily loop: plan, run, review, ship, with the three points where a person approves, and the amend path for a change of direction](assets/daily-loop.svg)

For each slice or change:

6. `/plan` writes `docs/plans/NNN-name.md`.
7. `/run` builds every task of the plan, each in a fresh agent, verifies
   each result, then calls the reviewers. You do not open a session per
   task.
8. `/ship` releases the change through the pipeline and verifies it.

`/run` uses `/build` and `/review` underneath. There are three ways to
execute a plan:

| Way | Who coordinates | When |
|---|---|---|
| `/run` | the session you opened; it starts one builder agent per task, then the reviewers | the default |
| `/build` per task, then `/review` | you, one fresh session per task | the tool has no agents, or you want to stay close to the work |
| not supported | an agent started by another session | a delegated coordinator cannot start builders or ask you a question, so `/run` stops and says so instead of building everything in one context |

A task marked `[parallel]` in a plan may be built at the same time as
another, each in its own git worktree. The mark is a permission: on a small
machine `/run` builds them one after another.

### The check command: two levels

Every project has one check command, created by `/skeleton` (or `/adopt`)
and written in `AGENTS.md`:

| Level | Runs | Used |
|---|---|---|
| `check` | every check that needs no network, and `.lintel/tools/check.py` | by builders, by `/run` after each task, before each commit |
| `check --full` | `check`, then the checks a profile marks `Needs network: yes`, such as dependency audits | in CI on every push; nothing is merged, shipped or released without it |

So a commit made offline passes, and an audit is never forgotten: `check`
prints one line for each check it left to `check --full`.

A rule counts as enforced only once it has been seen to fail. `/skeleton`
breaks each automatically enforced rule once on purpose. For the rule "one
adapter per outside system", the violation to try is the library imported
from another adapter, since a rule that only protects the core passes the
obvious test and still lets the library spread.

At any time:

- `/decide` records a decision and turns it into a check where possible.
- `/handoff` writes the state of the work into the repo before a session ends.
- `/reprofile` adds, removes or replaces a profile in a running project and
  plans the work to bring the project in line with it.
- `/amend` handles a change to the brief, the domain or the spec after work
  has been built: impact analysis first, your approval, then brief, domain,
  spec, decisions and plans updated in order, ending in a rework plan.
- `/compliance` (regulated rigor only) reviews sensitive data and traced
  decisions when a spec is written and when a change is built, and
  assembles the evidence for a recorded human approval before a release.

With staged delivery (`delivery/staged-release`), detailed in
[Staged releases](#staged-releases-dev-uat-prod):

- `/release` groups finished changes into a release candidate, deploys it
  to UAT and generates the test book for users.
- `/accept` processes the testers' answers, sorts each failure (defect,
  unclear scenario, new request, environment), drives fixes and retest
  rounds, and prepares the sign-off.
- `/ship` then promotes the accepted package to PROD.
- `/hotfix` fixes a production defect from the production tag, through UAT,
  and brings the fix back into development.

Existing project:

- `/adopt` brings a codebase under the framework without rewriting it.
  It writes a retro-spec of the behaviour it observes, one area at a time
  for a large codebase, mapping each criterion to the existing tests that
  prove it.

An extension to a shipped system starts as `docs/changes/NNN-name.md`, then
follows the daily loop.

## Documentation that stays true

Code written by agents is easy to produce and hard to enter. Lintel keeps
three things for the person who opens the project later, and treats each
as part of the change, not as a clean-up for afterwards.

| What | For whom | Written by | Kept true by |
|---|---|---|---|
| Documentation in the code: the purpose of every module and of every public class and function; comments that give reasons | whoever reads or changes a file | `/build`, with the code | the stack profile's documentation linter, required from `rigor/standard`; `/review` |
| `README.md`: from a fresh clone to a running, checked application | whoever installs or runs the project | `/skeleton` or `/adopt` | `/build` in the same commit as a change to install, configuration, run or check; `/review`; `/ship`, which follows it from a clean checkout; `docs_check.py` |
| `docs/architecture.md`: the whole system on one page | a newcomer to the code | `/skeleton` or `/adopt`, from a template | `/build` in the same commit as a change of structure; `/review`; `docs_check.py` |

The architecture page has the same sections in every project: one
paragraph, the context (who and what the system talks to), the building
blocks and which may depend on which, a Map of the folders, the main
entities, the main flows, where to start reading, and the decisions that
shape it. Diagrams are Mermaid blocks: text in the repository, reviewed in
a diff like code, drawn by GitHub, GitLab and most editors. Where a host
does not draw them, the Map and the text still read.
[A filled-in example](docs/architecture-example.md) shows the page for an
invented project.

`python .lintel/tools/docs_check.py` is the machine part, wired into
`check` by `/skeleton`. It fails when:

- a relative link in either document points nowhere;
- a path written in backticks, such as `backend/app/api`, no longer exists;
- the README does not point to the architecture page;
- the architecture page is still the template, has no diagram, or lists a
  path in its Map that does not exist;
- a folder tracked by git sits beside folders the Map lists and is not in
  it: the structure grew and the page did not.

It cannot judge whether a sentence is true. That is the reviewer's part:
`/review` has a Documentation category for a module without a stated
purpose, a README that misses a changed command, a diagram that misses a
new block.

Under `rigor/regulated`, documentation in the code goes further: private
members too, with arguments, return value and errors raised.

## Seeing where the project stands

![The status page is built from the files the lifecycle already writes: brief, domain, spec, decisions, plans, changes, releases and the git history go into status.py, which writes one page showing what is waiting for you, the stages, the criteria, the plans and recent commits](assets/status.svg)

While agents build, you do not have to read plans and git logs to know
where things are. Every project carries a second script next to `check.py`:

```
python .lintel/tools/status.py            writes status.html; open it in a browser
python .lintel/tools/status.py --watch    rewrites it every minute; the page reloads by itself
python .lintel/tools/status.py --text     a few lines, for a terminal or an agent's report
python .lintel/tools/status.py --json     the same data, for another tool
```

The page shows, top to bottom:

| Section | What it tells you | Read from |
|---|---|---|
| Waiting for you | drafts to approve, plans blocked or finished and not merged, releases not signed off, open questions | `Status:` lines, `Open questions` tables, plans |
| Lifecycle | each of the eight stages: done, in progress or not started | brief, domain, spec, decisions, `AGENTS.md`, plans |
| Acceptance criteria | how many are in a plan, built, and proved by a test, in total, per slice and per area | the spec, plan tasks, commit messages, `Proved by:` lines |
| Plans | tasks done out of total, the task being built and since when, the last note and commit | `docs/plans/` and git |
| Releases | status, scenarios passed and failed, signed off or not (staged delivery) | `docs/releases/` |
| Changes, recent commits | what is proposed, what just happened, on which branch | `docs/changes/` and git |

Nothing is recorded by the script: every figure is read again from `docs/`,
`AGENTS.md` and the git history each time it runs, so the page cannot drift
from the work and needs no upkeep. Like `check.py` it needs Python 3.10 or
later and nothing else, and the page is one self-contained file with no
server and no account. `/skeleton` adds `status.html` to `.gitignore`.

The one thing a workflow writes for it: `/run` adds a line to the plan's
Progress notes when it hands a task to a builder (`task 3 started`), so a
task is visible while it is being built and not only once it is done.
`/run` and `/handoff` end their report with the `--text` summary.

What it does not show: work that is not in this working tree (a branch
checked out elsewhere, another machine), and CI results. Domain, Design and
Skeleton have no approval line in their files, so they count as done once
a later stage has started.

## Staged releases: DEV, UAT, PROD

![Three environments. A release is built once in DEV and deployed to UAT with a test book; users test and answer; after a named sign-off the same package is promoted to PROD. A hotfix goes from the production tag through UAT and back to main](assets/staged-release.svg)

With `delivery/staged-release`, production keeps running on the last
accepted release while development continues. The package tested in UAT is
the one promoted to PROD, and schema and contract changes must keep the
previous release working.

### How users answer the acceptance tests

`/release` writes the scenarios in the users' own words and generates one
file, `uat-test-book.html`. Testers open it in any browser, with no account
and nothing to install. For each scenario they follow the steps and choose
"works", "does not work" or "could not test", add a comment, and attach
screenshots by picking a file or pasting from the clipboard. Their answers
are kept in the browser as they go. At the end they export a single results
file and send it back. A scenario marked as not working cannot be exported
without a comment. The book is available in English and French.

The returned files go in `docs/releases/<version>/results/`.
`.lintel/tools/uat_results.py` then extracts the screenshots, combines the
answers of all testers and writes `uat-summary.md`: the result per scenario
and per tester, and each failure with its comment and screenshots, which the
agent reads before proposing a fix. After fixes, a retest book contains only
the scenarios to run again. The same script, with `--require-complete`,
can gate the pipeline.

An agent never records a tester's answer or a sign-off.

## Where a person is needed

The loop runs without you between three points: you approve the plan, you
approve the merge, and you trigger the production deployment. An agent that
needs a decision stops and asks instead of guessing. A change of direction
adds a fourth: `/amend` shows you the impact and the options, and you choose
before any document is touched. Under the regulated profile, the release
approval is written down by a named person; an agent never records it.
With staged delivery, users test each release in UAT and the business owner
signs it off before promotion.

## Layout of this repository

```
core/
  lifecycle.md            stages, tracks, standing rules, how profiles hook in
  workflows/              one folder per workflow, each a SKILL.md
    frame/  domain/  spec/  integrate/  skeleton/
    plan/  build/  run/  review/  ship/
    decide/  handoff/  amend/  reprofile/  adopt/
  agents/                 builder, reviewer, security-reviewer, ux-verifier
  templates/              files created once in a project; on-demand/ ones
                          go to .lintel/templates/ for a workflow to copy
  tools/                  check.py, status.py and docs_check.py, installed in every project
profiles/
  stack/<slot>/<name>/    profile.json, PROFILE.md
  rigor/<name>/           a profile may add workflows/, agents/,
  delivery/<name>/        templates/ (created once in the project)
  pattern/<name>/         and tools/ (installed under .lintel/tools/)
docs/
  creating-a-profile.md   guides for people who use the framework
design/
  decisions/              why the framework itself is the way it is
scripts/
  install.py              installs, adds, removes, updates
  make_overview.py        regenerates the diagrams in assets/
tests/
  test_install.py         installer and shipped-file checks
assets/
  *.svg                   generated diagrams; do not edit by hand
AGENTS.md                 rules for working on Lintel itself
```

## Development

```
python -m unittest discover -s tests -v
```

The tests install the framework into temporary folders in several
combinations, check every shipped profile, workflow and agent for a valid
format, run each project's own `check.py` against hand edits, deletions
and old manifests, run `status.py` on a sample project and compare its
counts, run `docs_check.py` on documents that are true and on ones that
have drifted, exercise the acceptance test book and results scripts,
and fail if a diagram is out of date, a workflow names `docs/spec.md`
without the spec folder alternative, or a stack profile's `Checks` table
lacks its `Needs network` column.

## Limits

- Tested on small projects only so far. It has not been proven on a large
  codebase, with a large team, or on a long-running production system. The
  spec split by area and the retro-spec with `Proved by:` lines are meant
  for large codebases and are not yet proven on one.
- Stack profiles describe conventions, structure and required checks. They
  do not ship ready-made configuration files; the skeleton stage creates
  those and proves each rule by breaking it once.
- One back-end profile and two tool adapters so far.
- The status page reads documents written in the forms the templates give.
  A plan whose tasks are not numbered checkboxes, or a document without a
  `Status:` line, is shown with less detail, not with an error.
- `docs_check.py` verifies links, paths and the architecture Map, not
  meaning. A README that describes a command wrongly passes it; the
  reviewer and `/ship` are there for that.
- `/run` needs a tool whose main session can start agents. A coordinator
  that is itself a delegated agent is not supported; `/run` stops there.
- The acceptance test book keeps answers in the tester's browser until
  they export; a tester who clears browser data before exporting loses
  them. Results travel as files, not through a server.

## License

[MIT](LICENSE). You can use Lintel in any project, open or closed. The files
it installs into your project may be kept, changed and redistributed under
the same terms.
