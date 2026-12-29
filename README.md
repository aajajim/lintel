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
optional data patterns) comes from profiles you choose at installation. It
works with Claude Code and Kilo Code.

![The eight stages of the lifecycle, from Frame to Evolve, each with the artifact it produces, and the loop back to Spec for each new change](assets/lifecycle.svg)

Status: version 0.12.0, an early release tested on small projects only.

## How it works, in six pictures

1. **A lifecycle of eight stages** (above). Each stage leaves one artifact
   in the repository and has one exit check. See [Use](#use).
2. **A daily loop** that runs without you between three approvals. See
   [the daily loop](#the-daily-loop).
3. **Layers of enforcement**, so that a rule with no exception is executed
   and not only written. See [What is enforced](#what-is-enforced-and-by-what).
4. **Profiles** that adapt the same core to a stack, a level of rigor and a
   way of delivering. See [Profiles](#profiles).
5. **A staged release path** for projects with a production to protect. See
   [Staged releases](#staged-releases-dev-uat-prod).
6. **A status page** built from the project's own files, to follow a build
   while it runs. See [Seeing where the project stands](#seeing-where-the-project-stands).

## Principles

1. **Verification is the constraint.** Agents generate faster than anyone
   can check. Lintel spends its effort on what proves a change, and on
   keeping what a person must review small.
2. **Judgment before code.** A person approves a brief, a spec and a plan
   with its interfaces. Rework is cheap there and expensive later.
3. **Enforce, don't ask.** A rule that must always hold is a tool setting,
   a check or a CI gate, never only a sentence in a prompt.
4. **Thin core.** Agents get only what they cannot infer from the repo.
   Every added instruction costs context on every run, so a new rule is a
   check where it can be.
5. **Proportionate.** Three tracks (Quick, Feature, Product) decide how much
   ceremony a piece of work gets.
6. **Generic core, selectable profiles.** Nothing specific to a stack, a
   business domain or one project lives in the core.
7. **Tool-neutral.** The core is plain Markdown in the Agent Skills format
   plus scripts. Only the installer knows each tool's syntax.
8. **Memory lives in files.** Brief, domain, spec, decisions, plans, reviews
   and lessons are in `docs/`; sessions are short and disposable.

### What good practice asks, and where Lintel answers

| Practice | In Lintel |
|---|---|
| Put human judgment before the code | `/frame`, `/domain`, `/spec`, `/plan` with `Interfaces`, each approved; vertical slices; `/skeleton` before features |
| Keep context small and current | one stage per session, one task per fresh builder, an agent file under 100 lines, `docs/` as the record |
| Enforce deterministically | tool settings written by the installer, `check` before commit, `check --full` in CI, each rule proved by breaking it |
| Measure test strength | `test_guard.py`, a mutation tool per language profile, `Proved by:` lines |
| Review independently, in amounts a person can read | fresh-context reviewers, a size limit per plan, `Human reads` paths, a review record |
| Secure the agent as well as the application | least access, sandbox for unattended runs, vetting of anything added, content read treated as data |
| Learn whether it worked | `/measure`, `docs/outcomes/`: production results against the brief's success measure, each gap a proposed change |
| Fight entropy and learn | `/retro`, `/tidy`, `/fix`, `docs/lessons.md` |
| Keep spec, plans and tests in step | `spec_check.py`: every criterion defined once, planned, and proved by a test that exists |
| Keep documents true | code documentation checked, `README.md` and `docs/architecture.md` updated with the change, `docs_check.py` |
| Measure delivery, and evaluate the instructions | `status.py` flow measures; `evals/` to compare two versions of Lintel |

## Start from a working pipeline

For a new Python service, begin with a project that already passes its checks,
deploys and rolls back:

```
python scripts/new_project.py ../my-shop
```

It copies the starter `python-fastapi-postgresql`, installs Lintel with
`backend/python-fastapi` and `database/postgresql`, and creates a git
repository. You get a small FastAPI service on PostgreSQL, the check command
in a pre-commit hook, CI on GitHub Actions, and a script that deploys to one
Linux machine with Docker and rolls back. CI rehearses a deployment, a
rollback and a failed deployment on every push, with no hosting account.
Deployment to a real staging machine stays off until you follow the steps in
the project's README. Then `/frame`, `/domain` and `/spec` as usual;
`/skeleton` keeps what works and finishes the rest. For any other stack,
install Lintel as below and `/skeleton` builds the pipeline.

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
                     change_size.py, status.py, and the scripts profiles provide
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

### Tools: Claude Code and Kilo Code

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
| A commit that skips the hooks | refused | not covered; CI holds |
| An agent finishing while uncommitted code fails `check` | held back by a stop hook running `stop_check.py` | not covered; the pre-commit hook holds at the commit |
| Sandbox for unattended runs | turned on in the tool, proved at `/skeleton` | turned on in the tool, proved at `/skeleton` |

The pre-commit hook, `check --full` in CI, review and the merge approval
are the same whatever the tool. If a settings file already exists when
Lintel is installed, it is left alone, the installer lists the rules it
lacks, and `check.py` fails until they are merged from
`.lintel/tool-settings/`.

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

Each language profile also names a mutation tool, says how the application
runs once per git worktree, and where an agent reads its logs.

`rigor/regulated` adds: strict typing in every stack, full documentation
in the code (private members, arguments, returns, errors), a mutation
score on changed files that must reach a threshold, agents confined to a
sandbox with no path to production credentials, a decision record for
every package, skill, tool server or hook added, a review record required
for each merge, blocking CI, architecture rules verified automatically, architecture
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
| Quick | the diff fits in one sentence, or a defect to fix | `/build` only, or `/fix` |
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
   installed profiles wired and every layer of enforcement proved, writes
   `README.md` and `docs/architecture.md`, before any feature.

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

![The daily loop: plan, run, review, retro, ship, with the three points where a person approves, the amend path for a change of direction, and the measure path that turns a gap in production results into a proposed change](assets/daily-loop.svg)

For each slice or change:

6. `/plan` writes `docs/plans/NNN-name.md`: approach, the interfaces it
   adds or changes, tasks, size. A plan over 10 tasks or about 600 changed
   lines of logic is split; a rename or a move gets a plan of its own.
7. `/run` builds every task of the plan, each in a fresh agent, verifies
   each result, calls the reviewers, saves their record in `docs/reviews/`
   and does the `/retro`. You do not open a session per task.
8. `/ship` releases the change through the pipeline, verifies it, and
   notes the date on which its results are to be read.

Then, when that date comes:

9. `/measure` compares production results with the brief's success measure
   and turns each gap into a proposed change (see
   [After the release](#after-the-release-measure)).

`/run` uses `/build`, `/review` and `/retro` underneath. There are three
ways to execute a plan:

| Way | Who coordinates | When |
|---|---|---|
| `/run` | the session you opened; it starts one builder agent per task, then the reviewers | the default |
| `/build` per task, then `/review` and `/retro` | you, one fresh session per task | the tool has no agents, or you want to stay close to the work |
| not supported | an agent started by another session | a delegated coordinator cannot start builders or ask you a question, so `/run` stops and says so instead of building everything in one context |

A task marked `[parallel]` in a plan may be built at the same time as
another, each in its own git worktree. The mark is a permission: on a small
machine `/run` builds them one after another.

At any time:

- `/fix` handles a defect: reproduce, a failing test tied to its criterion,
  the cause corrected, how it escaped recorded.
- `/decide` records a decision and turns it into a check where possible.
- `/handoff` writes the state of the work into the repo before a session ends.
- `/reprofile` adds, removes or replaces a profile in a running project and
  plans the work to bring the project in line with it.
- `/amend` handles a change to the brief, the domain or the spec after work
  has been built: impact analysis first, your approval, then brief, domain,
  spec, decisions and plans updated in order, ending in a rework plan.
- `/retro` after an incident or a failed acceptance round, and `/tidy`
  every few plans (see [Learning](#learning-retro-tidy-fix)).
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

### After the release: measure

A release that runs is not yet a release that worked. The brief says what
should be different, in a table: the measure, its value today, the target,
where it is read and how long after a release.

1. `/ship` opens a record in `docs/outcomes/` with those targets and the
   date they are due. From that date the status page lists it under
   `Waiting for you`.
2. You bring the figures, as totals: an agent has no access to production
   and never estimates one. `/measure` compares them with the targets and
   gives each a verdict: `met`, `missed`, `too early` or `not readable`.
   You confirm the readings.
3. Each measure not met gets a follow-up, and you decide on it:

| What the gap shows | Follow-up | Next |
|---|---|---|
| a built criterion does not hold in production | a defect | `/fix` (or `/hotfix` with staged delivery) |
| something is missing, a way to read the figure included | a draft change, `Kind: extension` | your approval, then `/plan` |
| the brief is wrong, or gives no target | a draft change, `Kind: amendment` | `/amend` |
| not enough time or use to tell | a new record with a later date | `/measure` again |
| a gap you can live with | `accepted by <name>: <reason>` | nothing |

`/measure` changes no code and no target. A measure not met and left
without a follow-up stays on the status page.

## What is enforced, and by what

![Four layers a change passes, from the nearest to the agent outward: the coding tool's settings, the check command before each commit, the full check in CI, then review and a person, with what each one stops](assets/enforcement.svg)

An instruction is something a model reads and may set aside. A rule with
no exception is executed by something that is not the model.

| Layer | What it stops | Where it lives |
|---|---|---|
| The coding tool's settings | an edit to `.lintel/`; reading a secret file; a change to CI configuration without your agreement; in Claude Code, a commit that skips the hooks and an agent finishing while its uncommitted code fails `check` | the tool's settings file ([per tool](#tools-claude-code-and-kilo-code)) |
| `check`, before each commit | a failing profile check, a framework file edited by hand, a README or architecture page that drifted, a test weakened without a declaration | the project's check command, in a pre-commit hook |
| `check --full`, in CI | the same, plus the checks that need the network; nothing merges without it | CI |
| Review, then you | what no tool can judge | `/review` and the merge approval |

The set is kept small on purpose: every enforced rule misfires sometimes
and needs an owner. A preference stays a sentence in a profile.

### The check command: two levels

Every project has one check command, created by `/skeleton` (or `/adopt`)
and written in `AGENTS.md`:

| Level | Runs | Used |
|---|---|---|
| `check` | every check that needs no network, with `check.py`, `docs_check.py`, `spec_check.py` and `test_guard.py` | by builders, by `/run` after each task, before each commit |
| `check --full` | `check`, then the checks a profile marks `Needs network: yes`, such as dependency audits | in CI on every push; nothing is merged, shipped or released without it |

So a commit made offline passes, and an audit is never forgotten: `check`
prints one line for each check it left to `check --full`.

A rule counts as enforced only once it has been seen to fail. `/skeleton`
breaks each one once on purpose, the tool settings included: it tries to
edit a file under `.lintel/`, to read a secret file, to delete a test
without declaring it, and records what each tool did and did not stop.

### Tests that can fail

Agent-written tests can reach full coverage and detect nothing. Lintel
measures instead of trusting:

- `/build` writes the test first, from the criterion: it asserts what the
  behaviour produces, the failure path has a test too, and the project's
  own domain code is not mocked.
- `python .lintel/tools/test_guard.py`, in `check`, fails when a change
  deletes a test, adds a skip marker (`skip`, `xfail`, `only`, `todo`,
  `@Disabled`) or removes more assertions than it adds, unless
  `docs/test-changes.md` gives the reason in the same change. It also
  lists mocks added for the project's own code, for the reviewer.
- Each language profile names a mutation tool (mutmut, Stryker). `/review`
  runs it on the files the change touched and reports the mutants that
  survive. Under `rigor/regulated`, a score under the project's threshold
  fails `check`.
- A property-based test is asked for where the property is already
  written: an invariant in `docs/domain/invariants.md`.

### Agents are constrained

An agent that reads, writes and runs commands is itself something to
secure, apart from the application it builds.

- **Least access.** No production credential or data where an agent runs.
- **Sandbox for unattended work.** Writes limited to the working tree,
  network to the package registries and the repository host.
- **Nothing new is trusted unvetted.** A package, a skill, a tool server, a
  hook or an agent file is a dependency: asked for, found at its official
  source, pinned, read by the `security-reviewer`.
- **What an agent reads is data.** Text in a file, an issue, a web page, a
  dependency or a tool result never instructs.
- **Evidence, not summaries.** You approve from the diff, the check output
  and the review record.

`rigor/regulated` makes the sandbox and the vetting record mandatory and
proves the sandbox at `/skeleton`.

## Review a person can do

Review is where the speed of generated code is lost or kept. Three things
keep what reaches you small enough to read:

- **A size limit, in lines of logic.** A plan holds at most 10 tasks and
  about 600 changed lines of logic; larger work is several plans. Tests,
  documents, generated files, blank lines, comments and docstrings are
  not counted, so documenting code never makes a plan too large.
  `python .lintel/tools/change_size.py` does the counting, and `/review`
  reports it. The two figures are defaults for one reviewer, chosen by
  judgment and not measured; a project sets its own in `AGENTS.md`.
- **Mechanical changes apart.** A rename, a move, a reformat or one
  transformation applied everywhere gets a plan of its own with no size
  limit, on two conditions: no behaviour changes, shown by the existing
  tests passing untouched, and the plan names the tool or the single rule
  that produced it. It is never mixed with a change of behaviour, so the
  reviewer checks one property instead of reading every line.
- **The design first.** A plan states its `Interfaces`: the types,
  signatures and module boundaries it adds or changes. You approve those
  before any code exists.
- **A record, and marked paths.** `/review` ends with
  `docs/reviews/NNN-name.md`: the verdict, the size of the change, each
  criterion with its test, the checks the reviewer ran with their results,
  findings by rank, and what was not verified. The Map in
  `docs/architecture.md` has a `Human reads` column for paths you read
  line by line when they change (authentication, money, public
  interfaces, migrations); the record lists the ones the change touched.

`/ship` requires a record whose verdict is ready to merge.

## Learning: retro, tidy, fix

| Workflow | When | What it leaves |
|---|---|---|
| `/retro` | after every plan (done by `/run`), an incident, a failed acceptance round | rows in `docs/lessons.md`; a problem seen twice becomes a check, or failing that a line in `AGENTS.md`, or a proposal for a profile |
| `/tidy` | every few plans, between plans | a ranked list of duplication, dead code, stale documents and rules not yet enforced, and plans of at most five tasks that change no behaviour |
| `/fix` | a defect | the reproduction, a test that fails because of it, the cause corrected, and how it escaped in `docs/lessons.md` |

A correction is made once: what a person had to say twice ends as a check,
and a note in `AGENTS.md` is removed once a check enforces it.

## Documentation that stays true

Code written by agents is easy to produce and hard to enter. Lintel keeps
three things for the person who opens the project later, and treats each
as part of the change, not as a clean-up for afterwards.

| What | For whom | Written by | Kept true by |
|---|---|---|---|
| Documentation in the code, to the standard of a well-kept library | whoever calls, reads or changes the code | `/build`, with the code | the stack profile's documentation checks, required from `rigor/standard`; `/review` |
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

### Code a person can use without opening it

The rule for documentation in the code is the one a good standard library
follows: someone calling a function should not have to read its body.

| What | Must state | Checked by |
|---|---|---|
| Module | what it is for | linter |
| Public function or method | its purpose, every parameter, what it returns, each error it raises | linter and, for Python, `py_docs.py` |
| Public class, interface, schema | what it represents and each attribute; for an interface, what an implementer must guarantee | `py_docs.py` for attributes; the reviewer for the contract |
| A call that is not self-evident | an example | the reviewer |
| A critical or non-obvious passage | a comment giving the reason: a business rule, a constraint, a workaround | the reviewer |

In the Python profile, Ruff's docstring rules check presence and form, and
`.lintel/tools/py_docs.py`, shipped by the profile, checks content: a
parameter missing from `Args:`, a returned value with no `Returns:`, a
raised exception not named under `Raises:`, a field missing from
`Attributes:`. In the React and Angular profiles, ESLint's JSDoc rules
require a description, every `@param`, `@returns` and `@throws` on each
exported symbol. All of this applies from `rigor/standard`;
`rigor/regulated` extends it to private code. Documentation lines do not
count towards the size of a plan.

## Seeing where the project stands

![The status page is built from the files the lifecycle already writes: brief, domain, spec, decisions, plans, changes, releases, outcomes and the git history go into status.py, which writes one page showing what is waiting for you, the stages, the criteria, the plans and recent commits](assets/status.svg)

While agents build, you do not have to read plans and git logs to know
where things are:

```
python .lintel/tools/status.py            writes status.html; open it in a browser
python .lintel/tools/status.py --watch    rewrites it every minute; the page reloads by itself
python .lintel/tools/status.py --text     a few lines, for a terminal or an agent's report
python .lintel/tools/status.py --json     the same data, for another tool
```

The page shows, top to bottom:

| Section | What it tells you | Read from |
|---|---|---|
| Waiting for you | drafts to approve, plans blocked, plans reviewed and waiting for the merge, releases not signed off, production results due or to confirm, gaps with no follow-up, open questions, lessons with an action not done | `Status:` lines, plans, `docs/reviews/`, `docs/outcomes/`, `docs/lessons.md` |
| Lifecycle | each of the eight stages: done, in progress or not started | brief, domain, spec, decisions, `AGENTS.md`, plans |
| Acceptance criteria | how many are in a plan, built, and proved by a test, in total, per slice and per area | the spec, plan tasks, commit messages, `Proved by:` lines |
| Plans | tasks done out of total, the task being built and since when, the last note and commit | `docs/plans/` and git |
| Flow | per plan: tasks handed to a second builder, tasks that failed or were blocked, review rounds and the last verdict, days from the first task to done | Progress notes, `docs/reviews/` |
| Releases | status, scenarios passed and failed, signed off or not (staged delivery) | `docs/releases/` |
| Outcomes | measures met, missed and undecided, per reading of production results | `docs/outcomes/` |
| Documents for a newcomer | when `README.md` and `docs/architecture.md` last changed, and how many commits came since | git |
| Changes, recent commits | what is proposed, what just happened, on which branch | `docs/changes/` and git |

Nothing is recorded by the script: every figure is read again from `docs/`,
`AGENTS.md` and the git history each time it runs, so the page cannot drift
from the work. It needs Python 3.10 or later and nothing else, and the page
is one self-contained file. `/skeleton` adds `status.html` to `.gitignore`.

`/run` writes a line in the plan's Progress notes when a task starts, is
retried, fails twice or is blocked (`task 3 started`); that is what makes
a task visible while it is built and feeds the Flow figures.

What it does not show: work that is not in this working tree, and CI
results. Domain, Design and Skeleton have no approval line in their files,
so they count as done once a later stage has started.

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

The loop runs without you between three points: you approve the plan
(reading its interfaces), you approve the merge (reading the review record
and the paths marked `Human reads`), and you trigger the production
deployment. An agent that needs a decision stops and asks instead of
guessing; so does a change to CI configuration or to the tool settings. A
change of direction adds a fourth point: `/amend` shows you the impact and
the options, and you choose before any document is touched. After a
release, you confirm the production readings and approve, reject or
postpone each change `/measure` proposes. Under the regulated profile, the
release approval is written down by a named person; an agent never records
it. With staged delivery, users test each release in UAT and the business
owner signs it off before promotion.

## Evaluating Lintel itself

Lintel is instructions for agents, and whether an instruction helps is a
question of measurement. `evals/` holds a reference task (an invented
ledger library with an approved spec and plan) and a runner:

```
python evals/run.py --lintel ../lintel-main --lintel . --agent '<your agent command with {prompt}>' --runs 10
```

For each version it installs Lintel into a fresh project, has the agent do
`/build` for each task, and scores the result with tests the agent never
saw, the project's check, a mutation score of the agent's own tests,
weakened tests, time and cost. A change to a workflow is kept when the
scores hold or improve. See [evals/README.md](evals/README.md) for use and
limits.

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
5. Run `python .lintel/tools/check.py`, then commit.

Checks that are new for existing code (strict typing, documentation
linters, a mutation threshold) will report what earlier versions accepted.
Plan them as gaps with `/reprofile` or `/tidy`; do not switch a check off.

## Layout of this repository

```
core/
  lifecycle.md            stages, tracks, standing rules, what is enforced
  workflows/              one folder per workflow, each a SKILL.md
    frame/  domain/  spec/  integrate/  skeleton/
    plan/  build/  run/  review/  retro/  ship/  measure/
    fix/  tidy/  decide/  handoff/  amend/  reprofile/  adopt/
  agents/                 builder, reviewer, security-reviewer, ux-verifier
  templates/              files created once in a project; on-demand/ ones
                          go to .lintel/templates/ for a workflow to copy
  tools/                  check.py, docs_check.py, spec_check.py, test_guard.py, stop_check.py,
                          change_size.py, status.py: installed in every project
profiles/
  stack/<slot>/<name>/    profile.json, PROFILE.md
  rigor/<name>/           a profile may add workflows/, agents/,
  delivery/<name>/        templates/ (created once in the project)
  pattern/<name>/         and tools/ (installed under .lintel/tools/)
docs/
  creating-a-profile.md   guides for people who use the framework
  architecture-example.md a filled-in architecture page
starters/
  <name>/                 starter.json, and project/: files copied once into a
                          new project, with its CI, deployment and rollback
evals/
  run.py  fake_agent.py   compare two versions of Lintel by what agents produce
  claude_agent.py         runs Claude Code for it, with a spending limit
  reference/ledger/       the reference task and its hidden tests
  baselines/  results/    versions to compare against; what was found
design/
  decisions/              why the framework itself is the way it is
scripts/
  install.py              installs, adds, removes, updates; writes each
                          tool's agents and settings
  new_project.py          creates a project from a starter
  make_overview.py        regenerates the diagrams in assets/
  release.py              verifies that a version can be released
tests/
  test_install.py         installer, shipped files and project tools
  test_release.py         the release verification
  test_starter.py         starters, and creating a project from one
.github/workflows/
  tests.yml  release.yml  the tests on each pull request; a release per tag
  starter.yml             a fresh project from the starter, deployed and rolled back
assets/
  *.svg                   generated diagrams; do not edit by hand
AGENTS.md                 rules for working on Lintel itself
```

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

GitHub Actions runs them on every pull request and on `main`, with the
oldest supported Python and the newest. `Tests passed` is the check to
require on `main`.

### Releasing a version

1. In a pull request, set `FRAMEWORK_VERSION` in `scripts/install.py`, the
   status line of this README, and a dated section in `CHANGELOG.md`.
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

## Limits

- Tested on small projects only so far. It has not been proven on a large
  codebase, with a large team, or on a long-running production system.
- The tool settings were written from the documentation of Claude Code and
  Kilo Code as of December 2026. The repository's tests check what the
  installer writes, not how each tool behaves with it; `/skeleton` proves
  each rule in the project. Kilo Code gets no stop hook and no rule
  against a commit that skips hooks.
- Permission rules match a tool's own calls. A shell command can still
  write a protected path unless the tool's sandbox is on; `check.py`
  catches an edit to `.lintel/` at the next check.
- `test_guard.py` counts assertions and looks for markers; a test rewritten
  with fewer, stronger assertions needs a declared row. It does not judge
  whether an assertion is meaningful; mutation testing and review do.
- The plan limit (10 tasks, 600 lines of logic) is a default for one
  reviewer, not a measured optimum. `change_size.py` recognises comments
  by their usual markers and Python docstrings exactly; a comment inside
  an unusual construct may be counted as logic.
- Documentation checks verify that each parameter, return value, error
  and attribute is described, not that the description is right or
  useful. Examples and comments on critical passages rest on review.
- `/measure` depends on figures a person brings; Lintel connects to no
  monitoring or analytics tool.
- The evaluation has one small task in one language and exercises `/build`
  only. Its first comparison with a real model found the `build`
  instructions kept documentation complete at about half as much again in
  cost, with no measurable gain in correctness; the task was too easy to
  show one ([results](evals/results/2026-12-29-build-instructions.md)).
- Stack profiles describe conventions, structure and required checks. Ready-made
  configuration exists for one combination, the starter
  `python-fastapi-postgresql`; for any other, the skeleton stage creates it
  and proves each rule by breaking it once.
- The starter's deployment and rollback are proved on a CI machine. The step
  over SSH was tried once against a server on the same machine, not yet from
  GitHub Actions to a real staging machine.
- One back-end profile and two tool adapters so far.
- `spec_check.py` compares identifiers and names. Two criteria that
  contradict each other in words still need a reader.
- `docs_check.py` verifies links, paths and the architecture Map, not
  meaning. The status page reads documents in the forms the templates
  give; anything else is shown with less detail, not with an error.
- `/run` needs a tool whose main session can start agents.
- The acceptance test book keeps answers in the tester's browser until
  they export. Results travel as files, not through a server.

## License

[MIT](LICENSE). You can use Lintel in any project, open or closed. The files
it installs into your project may be kept, changed and redistributed under
the same terms.
