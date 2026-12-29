# Rigor: enterprise and regulated

Everything in the standard profile applies. In addition, every check that a
stack profile marks `regulated` is mandatory, and the rules below hold.

## Conventions

- **Strict typing.** The strictest mode of each language's type checker, on
  all code. No suppression without a comment giving the reason. Stack
  profiles that already require it from `standard` say so in their
  `Checks` table.
- **Documentation in the code.** What the standard profile asks of public
  code (purpose, parameters, return value, errors raised, attributes)
  holds for private code too. The documentation checks fail the build
  when one is missing.
- **Blocking CI.** CI runs `check --full`, the level that includes the
  checks needing the network. A merge is impossible unless all of these pass: types,
  documentation, tests with the coverage floor, security analysis, secret
  scan, dependency audit, architecture rules, performance budgets.
- **Architecture verified automatically.** Module boundaries and dependency
  direction are expressed as rules that fail the build, for every stack
  slot.
- **Architecture decisions traced.** Every architecture decision has a
  record in `docs/decisions/` before the code that depends on it merges.
- **Criteria traced to tests.** Every acceptance criterion that has been
  built carries a `Proved by:` line naming the tests that prove it.
- **Tests proved by mutation.** The mutation score on the files a change
  touches must reach the threshold chosen at the skeleton and recorded in
  a decision; below it, `check` fails. Every row in
  `docs/test-changes.md` is read by the reviewer.
- **Agents confined.** Unattended agent runs are opened with
  `python .lintel/tools/confined.py start`, with writes limited to the working tree and the network to the
  package registries and the hosts the decision lists. No production credential or
  production data is reachable from where an agent runs. A tool without a
  sandbox is opened with `--container`, on a network that gives the same
  limits.
- **Nothing added unvetted.** Each new package, skill, tool server, hook or
  agent file has a decision record naming its source and version, and is
  read by the `security-reviewer`, before it is used.
- **Reviews on record.** A merge is approved only with a review record in
  `docs/reviews/` whose verdict is ready to merge, and the person
  approving reads every file under a `Human reads` path.
- Light approval: not allowed. A person approves every merge.
- **Sensitive data known.** Every entity and field is classified in
  `docs/compliance/data-classification.md`.
- **Human approval before production.** A named person approves each
  release; the approval is recorded in
  `docs/compliance/release-approvals.md` before deployment.
- **Every build accounted for.** Each release has a list of everything in it
  and a record, signed by the pipeline, of what was built, from which commit
  and by which run. The deployment refuses a build without a valid record.
  Both files are kept in `docs/compliance/builds/<version>/`; without them
  `check --full` fails (`.lintel/tools/build_records.py`).
- **Audit trail of agent actions.** Every commit states the workflow, the
  plan or change, the task and the agent that produced it, as trailers at
  the end of the commit message:

  ```
  Workflow: build
  Plan: 003
  Task: 2
  Agent: builder
  ```

  CI rejects commits without them (`.lintel/tools/check_commit_trailers.py`).
  The main branch is protected: no direct push, no force push, so history
  cannot be rewritten.

## Checks

| Check                          | Enforced by                                  |
|--------------------------------|----------------------------------------------|
| Strict types                   | each stack profile's `regulated` type check  |
| In-code documentation          | each stack profile's documentation linter    |
| Coverage floor                 | threshold in CI                              |
| Static security analysis       | analyser in CI, findings block               |
| Secrets                        | secret scan before commit and in CI          |
| Dependencies                   | audit in CI; lock files; new ones approved   |
| Architecture rules             | boundary checks of each stack profile        |
| Performance budgets            | timed tests and size budgets                 |
| Mutation score, changed files  | each stack profile's mutation tool           |
| Test changes declared          | `.lintel/tools/test_guard.py`              |
| Tool settings in place         | `.lintel/tools/check.py`                   |
| Commit trailers                | `.lintel/tools/check_commit_trailers.py`   |
| Component list and signed build record | `.lintel/tools/build_records.py`, in `check --full`; the deployment refuses a build without them |
| Release approval present       | pipeline step reading the approvals file     |

## At domain

Classify every kind of data named in the glossary in
`docs/compliance/data-classification.md`. Ask who owns each and how long it
may be kept.

## At spec

Run the `compliance` workflow in its spec mode before asking for approval.

## At plan

Flag every task that touches data classified as sensitive or restricted,
and every task that needs an architecture decision. The decision record is
a task of its own, placed before the code that depends on it.

## At build

Add the commit trailers. Write the documentation with the code, not after.
Add each new test to its criterion's `Proved by:` line.
No sensitive data in logs, fixtures, tests or error messages.

## At review

Always call `security-reviewer`. Run the `compliance` workflow in its build
mode. A missing decision record or classification is a blocking finding,
and so are a criterion of the change without a `Proved by:` line, a
mutation score under the threshold, a row in `docs/test-changes.md` whose
reason does not hold, and a package, skill, tool server or hook added
without its decision record.

## At skeleton

Have the user open a session of each coding tool in use with
`python .lintel/tools/confined.py start`, and keep in the decision record
what `python .lintel/tools/confined.py` answers inside it. Record, in a decision, the mutation threshold, the allowed hosts,
and how agents are kept away from production credentials.

Have the pipeline list the components of each build and sign its record,
with a key no agent and no build step can read. A person makes the key and
writes its public half in `docs/compliance/builders`. Add
`python .lintel/tools/build_records.py` to `check --full`. Then offer the
deployment a build without a record, and one altered after it was signed:
both must be refused.

## At ship

Run the `compliance` workflow in its release mode. Do not ask for the
production deployment until the approval is recorded. Copy the build's
`components.json`, `record.json` and `record.json.sig` from the pipeline to
`docs/compliance/builds/<version>/`, unchanged, and commit them with the
release's row in `docs/release-log.md`.

## At triage

Evidence is held to `docs/compliance/data-classification.md`: a log line is
named by its time and request identifier, never copied. If personal data may
have been exposed, say so to the user before anything else: a legal deadline
may be running.

## At measure

Check each figure against `docs/compliance/data-classification.md` before
writing it down: a total over so few people that one could be recognised
is left out. The record names the person who supplied the figures and the
person who confirmed them.

## At amend

The impact report states the effect on data classification, on retention
and on existing approvals.

## When adopted

For a project that started under the standard profile:

- Fill `docs/compliance/data-classification.md` for every existing entity
  and field, with the user. This comes first; the other rules depend on it.
- Turn on each `regulated` check of each stack profile. Where the existing
  code does not pass, start from a recorded baseline that rejects new
  violations, and plan the backlog.
- Commit trailers are required from the adoption commit onward; give that
  commit as the base reference to the trailer check.
- Write decision records for the architecture choices already made, marked
  as recorded after the fact.
- Protect the main branch.
- Set up the signing of builds as `At skeleton` says. Give the first release
  that has a record to `build_records.py` as `--since`: earlier ones cannot
  be signed after the fact.
- Open unattended agent runs with `python .lintel/tools/confined.py start`, and measure the mutation
  score of the existing code before choosing the threshold.
