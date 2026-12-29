# Profiles

What differs between projects, and how to change it as a project grows.

![Five kinds of profile: stack, one per slot; rigor, one; delivery, one; data patterns, per entity; domain, optional](../assets/profiles.svg)

| Kind | How many | Shipped |
|---|---|---|
| **Stack**, by slot | one per slot, each slot optional | `frontend/react-ts`, `frontend/angular`, `backend/python-fastapi`, `database/postgresql`, `database/oracle`, `database/sqlite`, `storage/s3`, `auth/oidc`, `reporting/power-bi` |
| **Rigor** | exactly one | `rigor/standard` (default), `rigor/regulated` |
| **Delivery** | exactly one | `delivery/continuous` (default), `delivery/progressive`, `delivery/staged-release` |
| **Data pattern** | any number, added when the spec calls for them | `pattern/bitemporal`, `pattern/append-only`, `pattern/outbox`, `pattern/row-level-security`, `pattern/dynamic-fields` |
| **Domain** | any number | none shipped; the kind exists so a shared vocabulary can be packaged |

A stack profile brings its conventions, its folder structure and its list of
checks. Each check says from which rigor level it is required, and whether
it needs the network (see [the check command](what-is-enforced.md#the-check-command-two-levels)).

The Python back-end profile requires strict typing (mypy `--strict`) from
`rigor/standard`, and sets an object model: classes for domain entities and
values, for services and for adapters, each adapter behind a protocol and
handed to its service in one wiring module; stateless calculations stay
functions.

Each language profile also names a mutation tool, says how the application
runs once per git worktree, and where an agent reads its logs.

`rigor/regulated` adds: strict typing in every stack, full documentation
in the code (private members, arguments, returns, errors), a mutation
score on changed files that must reach a threshold, unattended agents
confined, with no path to production credentials, a decision record for
every package, skill, tool server or hook added, a review record required
for each merge, blocking CI, architecture rules verified automatically, architecture
decisions recorded before the code that depends on them, every built
acceptance criterion traced to its tests by a `Proved by:` line, a data
classification register, a named human approval recorded before each
release, a component list and a signed build record for each release, and an
audit trail of agent actions as commit trailers checked in CI. It also adds the `compliance` workflow.

`delivery/progressive` is for a service with real traffic: each change goes
to production on its own, to a small share of the users first, and is taken
back by itself when it breaks a service target. The Python starter's
deployment can already do it.

`delivery/staged-release` is for a project that has grown: production keeps
running on the last accepted release while development continues in DEV.
Finished changes are grouped into a release, packaged once for UAT, tested
by users, signed off, and the same package is promoted to PROD. It adds the
`release`, `accept` and `hotfix` workflows, a release record, and two
scripts for the acceptance test book (see below). Schema and contract
changes must keep the previous release working, so a rollback never needs
the data to be rolled back.

## Profiles change as the project grows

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

To write your own, see [docs/creating-a-profile.md](creating-a-profile.md).
A profile is a folder; it can live in its own repository, carry its own
version, and be used with `--profile-dir`.
