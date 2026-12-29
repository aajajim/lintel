# Using Lintel

The workflows, in the order a project meets them.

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
   Then `/screens` draws them as pages you click through and approve, before
   any code (see [Screens and test books](screens-and-test-books.md)).
4. `/integrate`, once per external system, writes its contract: interface,
   mapping, error handling, idempotency, reconciliation.
5. `/skeleton` builds the deployable empty shell with every check of the
   installed profiles wired and every layer of enforcement proved, writes
   `README.md` and `docs/architecture.md`, before any feature.

## The spec: one file, or one folder by area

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

## The daily loop

![The daily loop: plan, run, review, retro, ship, with the three points where a person approves, the amend path for a change of direction, and the measure path that turns a gap in production results into a proposed change](../assets/daily-loop.svg)

For each slice or change:

6. `/plan` writes `docs/plans/NNN-name.md`: approach, the interfaces it
   adds or changes, tasks, size. A plan over 10 tasks or about 600 changed
   lines of logic is split; a rename or a move gets a plan of its own.
7. `/run` builds every task of the plan, each in a fresh agent, verifies
   each result, calls the reviewers, saves their record in `docs/reviews/`
   and does the `/retro`. You do not open a session per task. It ends with a
   page on which you try the result; put your answers back and `/try` sorts
   them, before you approve the merge.
8. `/ship` releases the change through the pipeline, verifies it, and
   notes the date on which its results are to be read.

Then, when that date comes:

9. `/measure` compares production results with the brief's success measure
   and turns each gap into a proposed change (see
   [After the release](#after-the-release-measure)).

And when a service raises an alert, `/triage` turns it into one proposed
fix or change (see [When an alert is raised](#when-an-alert-is-raised-triage)).

A builder that finds more to do than the plan foresaw adds a task to the
plan, so `/run` picks it up.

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

### Work nobody watches

`/run` can build for an hour on its own. Open its session with:

```
python .lintel/tools/confined.py start claude
python .lintel/tools/confined.py start kilo --container <image> --network <network>
```

Inside, the agent cannot write outside the project or in `.lintel/`, read
the secret files or the hidden scenarios, or reach a host other than the
package registries. Add a host with `--allow-host github.com`, and pass on
a variable whose name looks like a secret with `--pass-env NAME`. What
follows `--` goes to the tool. `/run` begins by trying to get out; if it
can, it stops, unless you say that you will watch each step.

- **Claude Code** uses its own sandbox, on macOS, Linux and WSL2. Linux
  needs `bubblewrap` and `socat`. Native Windows has no sandbox: use WSL2 or
  a container.
- **Kilo Code** has no sandbox, and its rules do not hold for shell
  commands. It runs in a container, from an image you provide with Kilo
  Code, git and the project's tools. Without `--network` it has no network
  and cannot reach its model. Create one that leads only to the model and
  the registries.

### Hidden scenarios

Optional, for a check the builder cannot fit the code to:

1. Once the spec is approved, run
   `python .lintel/tools/confined.py start claude --scenarios`. The
   `scenario-writer` agent gets a copy of the spec, the domain and the
   contracts, and writes scenarios in `../<project>-scenarios`. It lists
   in `needs.md` what the spec does not say clearly enough to test.
2. Read them, commit them in that folder, and push it as a repository the
   builders have no access to. To keep it elsewhere, set
   `LINTEL_SCENARIOS`.
3. When a plan is built, run `python .lintel/tools/scenarios.py`, yourself
   or in CI. It names the criteria that fail and nothing else; give that to
   `/run`.
4. If the code seems right all the same, read the scenario with
   `--detail`. When both agree with the spec, the spec is unclear: correct
   it with `/amend`.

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
[Staged releases](staged-releases.md):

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

## After the release: measure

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

## When an alert is raised: triage

The spec states what a running service promises under `Service targets`:
how much of the time it answers, how many requests may fail, how fast it
is. `/skeleton` connects each target to an alert, and `spec_check.py` fails
when a target names an alert rule that does not exist or does not name it.

1. An alert reaches you. In a project made from the Python starter, a GitHub
   workflow asks the machine twice an hour and opens an issue; a repeat is
   noted in the same issue.
2. If the service is still down, go back to the previous version first:
   that is yours to decide, and `/triage` reminds you.
3. Run `/triage` with the issue. It opens one record in `docs/alerts/`,
   looks at what changed, asks you for the evidence it lacks, and proposes
   one next step. It holds no access to production and changes no code.
4. You accept or reject the proposal:

| What the evidence shows | Proposal | Next |
|---|---|---|
| the code breaks a criterion, a rule or a target | a defect | `/fix` (or `/hotfix` with staged delivery) |
| it was never specified, or the target has to change | a draft change | your approval, then `/plan` or `/amend` |
| the alert was wrong | a correction of the alert's rule | `/fix` |
| not enough to tell | the evidence needed | `/triage` again |

`alerts.py` keeps the records: while one is open, the same alert adds a line
to it and never a second proposal. An alert's text may have been written by
a stranger; the agent reads it as data. Nothing starts `/triage` by itself:
an agent started by a machine would need an account of its own, and a
budget.

### Tickets take the same way

A request that arrives as an issue goes through `/triage` too, once you have
put the label for it: `triage` in a project made from the Python starter,
where `python3 tools/tickets.py` lists what waits. The proposal is a draft
change with testable criteria and the questions the issue leaves open, a fix,
or the criterion or non-goal that says nothing is needed. An issue without the
label is left alone, since anyone may have written it. The label says that you
want it looked at; you still approve the change.

## How often, how well, at what cost

`/ship` adds a row to `docs/release-log.md` for each release, and says there
if one failed and when the service was restored. `status.py` reads from it
how often you release, how many releases failed, how long it took to
recover, and how long a plan takes to reach production.

`python .lintel/tools/cost.py --write` adds up the sessions of each plan, on
the machine where they ran, and writes a `Cost:` line in the plan. It counts
tokens, and money when the coding tool recorded it.

## Learning: retro, tidy, fix

| Workflow | When | What it leaves |
|---|---|---|
| `/retro` | after every plan (done by `/run`), an incident, a failed acceptance round | rows in `docs/lessons.md`; a problem seen twice becomes a check, or failing that a line in `AGENTS.md`, or a proposal for a profile |
| `/tidy` | every few plans, between plans | a ranked list of duplication, dead code, stale documents and rules not yet enforced, and plans of at most five tasks that change no behaviour |
| `/fix` | a defect | the reproduction, a test that fails because of it, the cause corrected, and how it escaped in `docs/lessons.md` |

A correction is made once: what a person had to say twice ends as a check,
and a note in `AGENTS.md` is removed once a check enforces it.

## Light approval

You approve every merge. A project with enough evidence of its own may let the
pipeline merge its smallest changes, and you read them afterwards. It is off
until you turn it on, in three steps:

1. **Evidence.** `python .lintel/tools/approval.py --evidence` counts the plans
   reviewed so far. It takes 50, with no blocking defect found later in a
   change rated low. `/fix` writes such a defect in the review record of the
   change that caused it, and the count starts again. Fifty is a judgement,
   not a measurement.
2. **Your decision.** Copy `.lintel/templates/docs/light-approval.md` to
   `docs/`, write who decided it and a limit, such as `3 in 7 days`, set
   `Status: on`, and merge that yourself.
3. **The pipeline.** It runs the main branch's copy of `approval.py` on each
   change that passed CI, and merges when it says yes. The Python starter has
   this workflow, and a switch of its own to stop it at once. Elsewhere, add it
   to your CI. An agent never merges.

It says yes only to a change rated low that builds one plan you approved
before, was reviewed as ready, and sits on top of the latest main branch.
Sign-in, money, migrations, secrets, deployment, the checks, dependencies,
agent files, a path marked `Human reads` and any document you approve (the
brief, the spec, a decision, a new plan) always wait for you. Settings and
evidence are read from the main branch, so a change cannot allow itself.

What it cannot know: whether a review record tells the truth. An agent wrote
it. The limit, the evidence and your reading afterwards are what catches that.

## Where a person is needed

The loop runs without you between three points: you approve the plan
(reading its interfaces), you try the result and approve the merge (reading the review record
and the paths marked `Human reads`; see [Light approval](#light-approval) for
the one exception), and you trigger the production
deployment. An agent that needs a decision stops and asks instead of
guessing; so does a change to CI configuration or to the tool settings. A
change of direction adds a fourth point: `/amend` shows you the impact and
the options, and you choose before any document is touched. After a
release, you confirm the production readings and approve, reject or
postpone each change `/measure` proposes, and accept or reject what
`/triage` proposes for an alert or a ticket. Under the regulated profile, the
release approval is written down by a named person; an agent never records
it. With staged delivery, users test each release in UAT and the business
owner signs it off before promotion.
