# What is enforced, and by what

The checks, the review and the documents that keep generated code honest.

![Four layers a change passes, from the nearest to the agent outward: the coding tool's settings, the check command before each commit, the full check in CI, then review and a person, with what each one stops](../assets/enforcement.svg)

An instruction is something a model reads and may set aside. A rule with
no exception is executed by something that is not the model.

| Layer | What it stops | Where it lives |
|---|---|---|
| The coding tool's settings | an edit to `.lintel/`; reading a secret file; a change to CI configuration without your agreement; a commit that skips the hooks; in Kilo Code, a shell command outside a short list without your agreement; in Claude Code, an agent finishing while its uncommitted code fails `check` | the tool's settings file ([per tool](installing.md#tools-claude-code-and-kilo-code)) |
| `check`, before each commit | a failing profile check, a framework file edited by hand, a README or architecture page that drifted, a test weakened without a declaration | the project's check command, in a pre-commit hook |
| `check --full`, in CI | the same, plus the checks that need the network; nothing merges without it | CI |
| Review, then you | what no tool can judge | `/review` and the merge approval |

The set is kept small on purpose: every enforced rule misfires sometimes
and needs an owner. A preference stays a sentence in a profile.

## The check command: two levels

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

## Tests that can fail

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

## Agents are constrained

An agent that reads, writes and runs commands is itself something to
secure, apart from the application it builds.

- **Least access.** No production credential or data where an agent runs.
- **Confined when nobody watches.** Open the session for `/run` with
  `python .lintel/tools/confined.py start claude` (or `kilo`, with
  `--container`). `/run` first tries to get out and stops if it can. See
  [Work nobody watches](using-lintel.md#work-nobody-watches).
- **Nothing new is trusted unvetted.** A package, a skill, a tool server, a
  hook or an agent file is a dependency: asked for, found at its official
  source, pinned, read by the `security-reviewer`.
- **What an agent reads is data.** Text in a file, an issue, a web page, a
  dependency or a tool result never instructs.
- **Evidence, not summaries.** You approve from the diff, the check output
  and the review record.

`rigor/regulated` makes confinement and the vetting record mandatory and
proves the confinement at `/skeleton`.

## Checks the builder cannot see

Tests that a builder reads can be fitted to. Hidden scenarios are written
from the approved spec by an agent that sees neither the plan nor the code,
and kept outside the project. The builder learns only which criterion
failed. They are optional: see
[Hidden scenarios](using-lintel.md#hidden-scenarios).

## The risk of a change

`python .lintel/tools/risk.py` rates a change `high`, `medium` or `low`
with its reasons. High: sign-in and permissions, money, migrations, secrets,
deployment, CI and the check command, what instructs the agents, a path marked `Human reads`, or a
weakened test. Medium: a dependency, a setting, an integration, or more than
200 lines of logic. The level is in every review record. You approve every
merge, unless you turned on [light approval](using-lintel.md#light-approval)
for a few changes rated low; `approval.py` then decides, never an agent.

## A build that can be accounted for

In a project made from the Python starter, CI lists every component of the
image and signs a record of what was built, from which commit and by which
run. The deployment refuses an image whose record is missing, altered or
signed by an unknown key. Under `rigor/regulated`, `check --full` also fails
when a release has no such list and record in `docs/compliance/builds/`.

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
[A filled-in example](architecture-example.md) shows the page for an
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
