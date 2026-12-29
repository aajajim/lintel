# Changelog

## 1.4.0 (2026-12-29)

S3 storage that works from the first day.

- **The company starter keeps files** when `storage/s3` is among the services
  chosen in `start.py`, or with `new_project.py --with storage/s3`: a screen to
  add, list and download them, the service, its table and its tests. Without
  it, nothing about files is in the project.
- **Locally**, each Podman environment and the tests get their own small S3
  server. **On OpenShift**, the company's storage is reached by settings, with
  the company's certificate.
- **The profile `storage/s3`** (0.2.0) says more: one bucket per environment,
  storages that are not Amazon's, certificates, the order of writing, downloads.
- **Parts of a starter.** A starter may hold working code for a profile it does
  not need itself, under `with/`; `scripts/starter_part.py` saves a change to one.
- Oracle and a read-only Hive source are possible later, not planned.
- Design record 0040.

To update a project, run the installer. It does not add the files' code to a
project that exists: use `/reprofile` for that.

## 1.3.0 (2026-12-29)

A starter for people who build inside a company.

- **`angular-fastapi-openshift`**: Angular screens and a Python service on
  PostgreSQL, in one image. `start.py` proposes it for Bitbucket Data Center,
  Jenkins and OpenShift. See `docs/company-starter.md`.
- **Environments on a laptop.** `tools/deploy.py` runs `dev`, `uat` and
  `preprod` with Podman, each with its own data. One image goes through all
  three; `rehearse` tries the upgrade and the way back.
- **The company's details are settings**: mirrors, certificate, base images,
  registry and scans in `deploy/company.json`. Empty ones use public sources.
- **OpenShift.** The same tool deploys to a test project, goes back, and writes
  the package that a company's deployment tool applies to production.
- **A company's folder may hold `files/`**, copied into each new project.
- **The first starter** runs with Podman too.
- **`docs_check.py`** no longer reports a file that git ignores.
- Design record 0039.

To update a project, run the installer. Nothing else is needed.

## 1.2.0 (2026-12-29)

What a person sees before the code, and tries before the merge.

- **`/screens`** draws the screens of an approved spec as pages to click
  through, with sample data, the chosen design system, and the empty, loading
  and error states. `screens.py` puts them in one file, `screens.html`, with
  phone, tablet and desktop widths and a place for your notes. Once you approve
  them, builders match them and `ux-verifier` compares.
- **`/try`** prepares a page for each plan: the steps, the expected result, and
  your answer. A failure becomes a task; the corrections come back on a new
  page. `/run` ends by preparing it, and `/ship` stops until it is accepted.
- **A plan says** on its `Test book:` line where that page is, or why there is
  nothing to try. A plan without the line works as before.
- **The status page** has a section with both, and the next step names them.
- **`spec_check.py`** also reports a screen that is incomplete or cites an
  unknown criterion, and a criterion that a test book leaves out silently.
- `uat_book.py` and `uat_results.py` now come with every project, at the same
  place, no longer with staged delivery only.
- Design record 0038.

To update a project, run the installer. Nothing else is needed.

## 1.1.0 (2026-12-29)

A guided setup: from nothing to a configured project in one command.

- **`scripts/start.py`** asks what a project needs, writes the answers in
  `docs/setup.md`, installs the matching profiles or copies the starter that
  fits, and says what comes next. Edit the file and run it again to change an
  answer.
- **A company's answers.** `--company <folder>` takes a `setup.md` with what
  the company decided, and its own profiles; only the rest is asked.
- **Design systems.** The front-end profiles propose three each, all under an
  open licence; you can name your own.
- **`ready.py`** says what a machine lacks: commands, containers, the package
  mirror, the repository.
- **The next step** is on the status page and in `status.py --text`.
- **A model per kind of agent**: `install.py --model build=... --model
  review=...`, for a project with one coding tool.
- **Kilo Code asks before a shell command** outside a short list, and refuses a
  commit that skips the hooks. Only new projects get this: to have it in yours,
  copy the `bash` part of `.lintel/tool-settings/kilo.json` into `kilo.jsonc`.
- Design record 0037.

To update a project, run the installer. Nothing else is needed.

## 1.0.0 (2026-12-29)

Earned autonomy: a project whose own reviews show that it can may let the
pipeline merge its smallest changes. What Lintel promises to keep is written
down. It has still been used on small projects only.

- **Light approval**, off by default. With `docs/light-approval.md` turned on by
  a person, `approval.py` says whether the pipeline may merge a change: rated
  low, one approved plan, reviewed, within the limit, and only after 50
  reviewed plans with no blocking defect found later in a low-risk change.
  Sign-in, money, migrations, deployment, the checks, agent files and every
  document a person approves always need a person. `rigor/regulated` forbids it.
- The Python starter has the workflow that merges, with an off switch.
- `/fix` writes in the review record of the change that caused a defect that
  it was found later.
- **Tickets.** `/triage` turns an issue you labelled into a draft change, a
  fix, or a reason why nothing is needed. In the starter, `tools/tickets.py`
  lists the queue. An issue nobody labelled is not taken.
- `risk.py` also rates high a change of the check command, and of a path whose
  `Human reads` mark the change removes.
- **Stability.** `docs/stability.md` says what keeps working until version 2;
  the tests hold Lintel to it.
- Design records 0034 to 0036.

A third coding tool and a second starter wait for a project that asks.

To update a project, run the installer. Nothing changes until you turn it on.

## 0.16.0 (2026-12-29)

Safer releases: only a build that can be accounted for is deployed, and a new
version proves itself before it replaces the old one.

- The Python starter lists the components of each image and signs a record of
  its build. The deployment refuses an image without a valid one.
- It starts a new version beside the one in service, so no request is lost.
  It can give it a share of the callers first, and takes it back when it
  breaks a target. CI rehearses both with a version that fails on purpose.
- `rigor/regulated` requires the list and the signed record for each release:
  `build_records.py`, in `check --full`.
- New profile `delivery/progressive`.
- The tests update projects made with 0.11.2 and every later version.
- Design records 0032 and 0033.

To update a project, run the installer. A project with `rigor/regulated` then
needs what the profile's `When adopted` says about the signing of builds.
Files copied from the starter are yours and do not change; to have the new
deployment, copy `deploy/`, `tools/` and `.github/workflows/` from a new
project, then stop the application once on each machine (`docker compose
down`, which keeps the data): the proxy now takes its port.

## 0.15.0 (2026-12-29)

Production talks back: what a service promises is written down, a broken
promise raises an alert, and an alert becomes one proposal.

- The spec has `Service targets` (`ST-n`): availability, errors, speed.
  `/spec` asks for them, `/skeleton` connects each to an alert, and
  `spec_check.py` fails when a target and its alert rule do not agree.
- The Python starter has a monitor (Prometheus) with one tested rule per
  target. A GitHub workflow turns each alert into one issue, and notes when
  it stops and comes back. CI stops the service and sees the alert.
- New workflow `/triage` and tool `alerts.py`: one record per alert in
  `docs/alerts/`, one proposal, no access to production.
- `/ship` keeps `docs/release-log.md`. `status.py` shows release frequency,
  failed releases, recovery time and the time from plan to production.
- `cost.py` adds up what each plan cost from the coding tool's sessions.
- Design records 0029 to 0031.

To update a project, run the installer. An approved spec gets its service
targets through a change document; the table to copy is in
`core/templates/docs/spec.md`.

## 0.14.0 (2026-12-29)

Independent checks: an agent nobody watches cannot leave the project, and
the code can be held against scenarios its builder never sees.

- `confined.py start <tool>` opens Claude Code in its sandbox, or Kilo Code
  in a container: no write outside the project or in `.lintel/`, no reading
  of secrets, no host but the package registries and those you name.
  `confined.py` tries to get out from inside; `run` does that first and
  stops when it can.
- New agent `scenario-writer` and tool `scenarios.py`, both optional:
  scenarios written from the approved spec without the plan or the code,
  kept in a folder beside the project, run before the review. The builder
  learns only which criterion failed.
- `risk.py` rates each change low, medium or high, with its reasons, in the
  review record. No approval depends on it.
- Lintel's settings are now tried on the real Claude Code and Kilo Code, by
  `tests/real_tools.py` and a job in CI, with no model and no account.
  Found that way: Kilo Code's rules do not hold for its shell commands.
- A larger evaluation task for `plan`: 8 areas, 34 rules, 13 conflicts.
- Parallel builders use `.worktrees/` inside the project.
- Evaluated on included usage: two confined builds passed every hidden test,
  and the scenarios caught a defect the tests let through
  ([results](evals/results/2026-12-29-independent-checks.md)).
- Design records 0026 to 0028.

To update a project, run the installer, add `.worktrees/` to `.gitignore`,
and open the session for `run` with `confined.py start`.

## 0.13.0 (2026-12-29)

Know what helps: the documents are checked against each other, and the
instructions are measured.

- New tool `spec_check.py`, part of `check`: a criterion defined twice, in
  no slice or under another area's prefix; a plan that cites a criterion
  that does not exist or claims one no task covers; a rule that is not
  written; a `Proved by:` naming a test that is gone. `--drafts` judges
  documents before approval; `spec`, `plan` and `adopt` use it in place of
  exit checks an agent confirmed about its own work.
- Four more evaluation tasks: a harder one for `build`, and the first for
  `review`, `plan` and `spec`, scored by planted defects and contradictions.
- A pull request that changes a workflow or an agent needs an evaluation, or
  a stated reason for none; CI checks it.
- `claude_agent.py` can be held to the usage a Claude plan includes.
- `build` is a third shorter; what the project's `AGENTS.md` already says is
  no longer repeated in it. A task is ticked only when its criteria hold
  everywhere, and what is left becomes a task. Measured: as correct as before,
  and every criterion now names its test.
- `plan` holds each criterion against the rules, invariants, decisions and
  older criteria, and raises what disagrees.
- The README is a short entry page; the details are in guides under `docs/`.
- Design records 0023 to 0025.

To update a project, run the installer, then add
`python .lintel/tools/spec_check.py` to the check command. It may report
disagreements that were there before: correct the document that is wrong.

## 0.12.0 (2026-12-29)

The loop closes after the release: production results are compared with
the brief, and a gap becomes a proposed change. A new Python project can
start from a pipeline that already works.

- New workflow `measure`: a person brings the figures and confirms the
  readings; each measure not met gets a follow-up (a draft change, a
  defect for `fix`, a later reading, or a gap accepted by name). It
  changes no code, no brief and no target.
- `ship` opens a record in `docs/outcomes/`, from an installed template,
  with the date the results are to be read.
- The brief's success measure is a table: today, target, where it is read
  and how long after a release. `frame` asks for them; `spec` adds a
  criterion for a measure the system must record itself.
- `status.py` shows the outcomes and lists, under `Waiting for you`, a
  reading that is due, one to confirm, and a gap with no follow-up.
- Profiles can carry an `At measure` section; `delivery/staged-release`
  and `rigor/regulated` do.
- A starter with a working pipeline, `python-fastapi-postgresql`: a small
  FastAPI service on PostgreSQL with every `standard` check of its profiles
  wired, CI on GitHub Actions, and deployment and rollback on one Docker
  machine. `scripts/new_project.py` creates a project from it.
- `skeleton` starts from what a starter brought, when there is one.
- A workflow creates a fresh project from the starter and takes it through
  its checks, a deployment and a rollback.
- First evaluation against a real model, in `evals/results/`: the `build`
  instructions against a three-line version of them.
- `evals/claude_agent.py` runs Claude Code for `run.py` with a spending
  limit and the hidden tests out of sight; `evals/baselines/minimal/` is the
  version without the instructions.
- `run.py` counts agent sessions that failed, so that they are not read as
  poor work.
- Design records 0021 and 0022.

To update a project, run the installer. A brief written as prose still
works; add the targets with `amend` when `measure` cannot read them.

## 0.11.2 (2026-12-24)

Lintel's own scripts meet the documentation standard it sets.

- Every function, class and command in `core/tools/`, `scripts/`, the
  profiles' tools and `evals/` now states its purpose, parameters, return
  value and errors raised. No behaviour changed: a documentation-only
  change, which `change_size.py` measures at one line of logic (the
  version number).
- A test runs the Python profile's `py_docs.py` over those scripts, so
  they stay documented.
- Lintel's tests run in CI on every pull request and on `main`, and a
  pushed version tag publishes a GitHub release, verified by the new
  `scripts/release.py`. Nothing changes in what is installed in a project.
- Design record 0020.

## 0.11.1 (2026-12-24)

Two corrections to 0.11.0.

- The size of a plan is counted in lines of logic. Tests, documents,
  generated files, blank lines, comments and docstrings are set aside, so
  documenting code never makes a plan too large. New tool
  `change_size.py` does the counting; `review` uses it.
- A mechanical change (a rename, a move, a reformat, one transformation
  applied everywhere) gets a plan of its own with no size limit, provided
  no behaviour changes (existing tests pass untouched) and the plan names
  the tool or rule. `plan`, `build`, `review` and `tidy` say so.
- Documentation in the code is raised to the standard of a well-kept
  library, from `rigor/standard`: every public function states its
  purpose, each parameter, its return value and each error raised; every
  class and interface its attributes; an example where a call is not
  self-evident; a reason at each critical passage. `regulated` extends it
  to private code.
- The Python profile ships `py_docs.py`, which checks the content of
  Google-style docstrings (`Args:`, `Returns:`, `Yields:`, `Raises:`,
  `Attributes:`); Ruff keeps presence and form. The React and Angular
  profiles name the ESLint JSDoc rules that require descriptions, params,
  returns and throws on exported symbols.
- Design record 0019; record 0016 amended.

## 0.11.0 (2026-12-24)

A review of Lintel against current practice for building with coding
agents. Twelve improvements, and existing rules amended where they were
only written.

Enforcement and tests:

- The installer writes each tool's settings file once
  (`.claude/settings.json`, `kilo.jsonc`): edits to `.lintel/` refused,
  secret files not read, CI configuration changed only with a person's
  agreement; for Claude Code also a commit that skips hooks refused, and a
  stop hook. A copy goes to `.lintel/tool-settings/`; `check.py` reports a
  required rule that is missing.
- New tool `stop_check.py`: holds an agent back while its uncommitted code
  fails `check`.
- New tool `test_guard.py`, part of `check`: a deleted test, an added skip
  marker or a net loss of assertions fails unless declared in
  `docs/test-changes.md`.
- Language profiles name a mutation tool. The reviewer runs it on changed
  files; under `regulated` a score under the threshold fails `check`.
- `build` says what a test must assert; the standing rule on tests and CI
  configuration is now backed by the two tools and the settings.

Agent security:

- Lifecycle section `Agents are constrained`; standing rule that what an
  agent reads is data; `Agent surface` item for the security reviewer;
  sandbox, vetting record and review record mandatory under `regulated`.

Review:

- A plan is capped at 10 tasks and about 600 changed lines outside tests,
  and states its `Interfaces`. The architecture Map gains `Human reads`.
- `review` writes a record in `docs/reviews/` from an installed template;
  `run` saves it, `ship` requires it.

Learning:

- New workflows `retro`, `tidy` and `fix`; `docs/lessons.md`. The Quick
  track covers a defect through `fix`. `run` does the retro.

Measurement:

- `status.py` adds a Flow section (retries, stops, review rounds, days
  per plan), reads review verdicts and lessons, and lists them under
  `Waiting for you`. `run` logs `task n retried`.
- `evals/`: a reference task and a runner that compares two versions of
  Lintel by hidden tests, mutation score, weakened tests, time and cost.

Runtime the agent can read:

- The Python profile runs one instance per worktree, writes logs an agent
  can read, checks performance targets from `standard`, and asks for a
  property-based test per data invariant.

Also: the project `AGENTS.md` template is rewritten and shorter; README
restructured with a table of practices, the enforcement figure, a tool
comparison and an update guide; design records 0013 to 0018.

To update a project, see `Updating a project from an earlier version` in
the README.

## 0.10.0 (2026-12-24)

Documentation that stays true: in the code, in the README, and on one
architecture page.

- Documentation in the code is required from `rigor/standard`: every
  module, and every public class and function, states its purpose. The
  Python profile checks it with Ruff's docstring rules; the React and
  Angular profiles with ESLint JSDoc rules on exports. `regulated` keeps
  the fuller form (private members, arguments, return value, errors).
- `docs/architecture.md`, a new project document created from a template:
  one paragraph, context, building blocks, a Map of the folders, main
  entities, main flows, where to start reading, decisions that shape it,
  with Mermaid diagrams. `skeleton` and `adopt` write it.
- `skeleton` writes `README.md` to a stated content and follows it from a
  fresh clone.
- `build` has a new step: document the code written, and update
  `README.md` and `docs/architecture.md` in the same commit as a change
  that affects them. `review` has a Documentation category. `ship`
  follows the README from a clean checkout.
- `.lintel/tools/docs_check.py`, installed in every project and wired into
  `check`: fails on a dead link or path in either document, a README that
  does not point to the architecture page, an architecture page still the
  template or without a diagram, a Map path that does not exist, and a
  tracked folder beside those in the Map that is not listed.
- `status.py` shows when `README.md` and `docs/architecture.md` last
  changed and how many commits came since.
- The lifecycle gains a section `Documents that stay true`; the project
  `AGENTS.md` template names both documents and the rule. The lifecycle
  figure names them at Skeleton. Design record 0012.

To update a project: run the installer once. It creates
`docs/architecture.md` as a template if the project has none. Have it
filled in (the `adopt` workflow's step 4 describes how), correct the
README, then add `python .lintel/tools/docs_check.py` to the check
command. The documentation linters now required from `standard` will
report existing code: plan it as a gap, with a ratchet if it is large.

## 0.9.1 (2026-12-24)

Python back-end profile (`backend/python-fastapi`):

- Strict typing is required from `rigor/standard`: the `Types` check is
  now mypy `--strict`, and the separate `regulated` row is gone. Every
  parameter, return value and attribute is annotated; `Any` and
  `# type: ignore` need a comment giving the reason.
- New section `Object model`: classes where state, identity or a boundary
  is involved, functions elsewhere. Domain entities and values are
  classes; each adapter is a class behind a `typing.Protocol` declared in
  `services`; a service is a class that receives its adapters through its
  constructor; `wiring.py` is the one module that hands real adapters to
  services; a stateless calculation stays a function; inheritance is not
  a way to share code.
- Layer rules follow: `services` names adapters by protocol, `api` may
  import `wiring`. The skeleton's endpoint shows the model and proves
  strict typing by a deliberate violation. `At build` and `At review`
  name what to do and what to look for.
- Design record 0011.

A project already built with this profile: after updating, mypy in strict
mode will report what the default mode accepted. Treat it as a gap: plan
it with `/reprofile` or a change, do not switch the check off.

## 0.9.0 (2026-12-21)

- `.lintel/tools/status.py`, installed in every project: shows where the
  project stands, read from `docs/`, `AGENTS.md` and the git history each
  time it runs. It writes `status.html`, one self-contained page: what is
  waiting for a person, the eight stages, acceptance criteria planned,
  built and proved (in total, per slice, per area), each plan with its
  tasks and the one being built, releases, changes and recent commits.
  `--text` prints a short summary, `--json` the data, `--watch` rewrites
  the page every minute. Standard library only; it records nothing.
- `run` adds a line to the plan's Progress notes when it hands a task to a
  builder (`task 3 started`), and when a task is blocked or has failed
  twice, so that work in progress is visible. `run` and `handoff` end
  their report with the `--text` summary.
- `skeleton` and `adopt` add `status.html` to `.gitignore`.
- The lifecycle gains a section `Where the project stands`; the project
  `AGENTS.md` template and the plan template name the status command and
  the Progress line.
- A fifth figure, `status.svg`. Design record 0010.

To update a project: run the installer once, then add `status.html` to
`.gitignore`.

## 0.8.0 (2026-12-21)

Four corrections from the first project built end to end with Lintel.

- `run`: the coordinator is the session the person opened. A coordinator
  that was itself started as an agent cannot start builders or ask a
  question; it now stops and says so instead of building in one context.
  `Without agent support` becomes `When agents cannot be started` and
  covers both cases. `[parallel]` is stated as a permission, not an
  obligation.
- The check command has two levels. `check` runs everything that needs no
  network and is used by builders, by `run` and before each commit;
  `check --full` adds the network checks and runs in CI, and is required
  to merge, ship and release. `check` names each check it leaves out.
  A commit made offline no longer fails on the dependency audit.
- Stack profiles: the `Checks` table gains a `Needs network` column
  (`yes` or `no`). The installer prints a note for a stack profile, built
  in or external, whose table lacks it, and treats its checks as `no`.
- One adapter per outside system now reads: the client library is imported
  in its own adapter and nowhere else, other adapters included. The Python
  profile asks for the import contract with the whole application as
  source and the adapter as the only exception, proved by a violation from
  a second adapter, and gains an `At integrate` section. `integrate`,
  `review` and the storage profile say the same.
- Standing rule added to the lifecycle: a rule counts as enforced only
  once it has been seen to fail.
- SQLite profile: the skeleton creates two tables linked by a foreign key,
  since one table cannot prove foreign keys are enforced.
- The project `AGENTS.md` template has one line per check level.
- Design records 0008 and 0009. The daily-loop figure names the check
  after each task and the full check at ship.

To update a project: run the installer once. A project keeps its single
check command until it splits it; nothing fails if it does not.

## 0.7.1 (2026-12-09)

- The installer copies Lintel's licence to `.lintel/LICENSE`, so the
  files a project vendors carry their MIT licence with them (a project's
  third-party notices can point at it). It is an owned file, checked like
  the others.

## 0.7.0 (2026-12-09)

- Spec as a folder for large projects: `docs/spec/` with one file per
  functional area and an index, `docs/spec/README.md`, listing each area,
  its file and its criterion prefix. `docs/spec.md` stays the default.
  The `spec` workflow creates the folder from templates installed under
  `.lintel/templates/`; nothing is created by default.
- Criteria in a split spec are `AC-<AREA>-n`. Identifiers are never
  renumbered or reused, prefixes never changed or reassigned, and a spec
  split later keeps its `AC-n` identifiers.
- `Proved by:` line on a criterion, naming its tests. Mandatory in the
  retro-spec written by `adopt`, which can now proceed one area at a time;
  a criterion with `Proved by: none` gets a characterisation test before
  its area is changed. Mandatory for built criteria under `rigor/regulated`.
- Lifecycle, workflows, agents, templates, the staged-release and regulated
  profiles, and the profile guide name the spec as `docs/spec.md` or
  `docs/spec/`.
- `.lintel/tools/check.py`, installed in every project: verifies with the
  standard library only that no file the framework owns is missing or
  edited by hand, for use in the project's check command and CI without a
  Lintel checkout. The `skeleton` and `adopt` workflows wire it in.
- The manifest records a sha256 of every owned file (`sha256`). A manifest
  from an earlier version must be updated once with the installer.
- `install.py --check` shares its comparison with `check.py` and also
  reports missing or stale hashes in the manifest.
- Templates under `templates/on-demand/` are installed in `.lintel/templates/`
  instead of being created in the project. A template `<name>.md` is not
  created where the project keeps a folder `<name>/`.

## 0.6.0

- The framework is named Lintel.
- Released under the MIT license.
- In a project, the framework's folder is `.lintel/` (previously
  `.framework/`), with its manifest at `.lintel/manifest.json`.

## 0.5.0

- Clear separation in a project: everything the framework owns is under
  `.framework/` (lifecycle, profiles, catalogue, scripts, `manifest.json`)
  or in the tool folders; `docs/` holds only the project's documents.
  Replaces `docs/` + `framework/`, `tools/` + `framework/` and the manifest
  at the project root.
- `install.py --check` verifies the framework's files in a project without
  changing anything, for use in CI.
- Profiles ship scripts in `tools/` instead of `managed/`.
- The single overview diagram is split into four figures (lifecycle, daily
  loop, staged release, profiles), each placed in its README section.
- `design/decisions/` records the framework's own design choices; a test
  rejects project artifacts in the framework repository.

## 0.4.0

- New workflow `reprofile`: add, remove or replace a profile in a running
  project, with a `When adopted` section in profiles and a plan to close the
  gaps. Covers the move from continuous to staged delivery after a first
  release.
- Installer: `--add` of a stack slot, rigor or delivery profile replaces the
  current one.
- Data patterns are scoped per entity: `Data patterns` table in the spec,
  required by every pattern profile and checked at review.
- Continuous delivery states that a project may run locally until its first
  release.

## 0.3.0

- New profile kind `delivery`, exactly one per project:
  `delivery/continuous` (default) and `delivery/staged-release`.
- Staged release: DEV, UAT and PROD; `release`, `accept` and `hotfix`
  workflows; release record and environments templates; rules for
  backward-compatible migrations and contracts.
- Acceptance test book: a single HTML file testers fill in, with comments
  and screenshots, exporting one results file; a script that combines the
  results and extracts the screenshots.
- Profiles can ship `managed/` files, replaced on update. The commit
  trailer check moved there.

## 0.2.0

- Profiles: stack (by slot), rigor, data pattern and domain, selected at
  installation and recorded in `.framework/manifest.json`.
- Stack profiles: React, Angular, Python with FastAPI, PostgreSQL, Oracle,
  SQLite, S3-compatible storage, OpenID Connect, Power BI.
- Rigor profiles: standard and regulated. The regulated profile adds the
  `compliance` workflow, a data classification register, a release approvals
  log and a commit-trailer check.
- Data patterns: bitemporal history, append-only tables, transactional
  outbox, row-level security, catalogue-driven dynamic fields.
- New stage and workflow `domain` between Frame and Spec.
- New workflow `integrate` and a contract template for external systems.
- Installer: selection, add, remove, update; framework-owned files are
  replaced, project-owned files are never overwritten; external profile
  folders.
- Tests for the installer and the shipped files.
- The stack document `docs/stack.md` is replaced by `.framework/profiles/`.

## 0.1.0

- Lifecycle, twelve workflows, four agents, installer for Claude Code and
  Kilo Code.
