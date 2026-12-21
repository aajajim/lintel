# 0010: The status page is derived from the project's files and records nothing

Date: 2026-12-21
Status: accepted

## Context

While agents build a plan, the person who owns the project wants to know
what has been achieved, what is being built and what is waiting for them.
The information exists, but spread over the brief, the spec, the plans,
the changes, the releases and the git history. On the first project built
end to end with Lintel, following a build meant asking the agent for a
status, or reading plan files and logs. A task was also invisible until it
was finished: nothing said which one a builder was working on.

## Decision

- The core ships `core/tools/status.py`, installed in every project at
  `.lintel/tools/status.py`, an owned file like `check.py`: standard
  library only, Python 3.10 or later, git used if present.
- It holds no state. Each run reads `docs/`, `AGENTS.md` and the git
  history and computes everything again: the state of each stage, the
  criteria in a plan, built and proved, each plan's tasks, releases,
  changes, recent commits, and a list of what is waiting for a person.
- It writes one self-contained page, `status.html`, at the project root,
  ignored by git. `--text` prints a summary, `--json` the data, `--watch`
  rewrites the page at an interval and makes it reload itself.
- A criterion is built when a finished task or a commit message cites it,
  and proved when its `Proved by:` line names a test.
- The only writing added to a workflow: `run` adds a line to the plan's
  Progress notes when it hands a task to a builder, and when a task is
  blocked or has failed twice. The builder's commit carries the line.
- Domain, Design and Skeleton have no approval line in their files. They
  are shown as done once a later stage has started; the page says so.

## Alternatives considered

- A status file the agents keep up to date: a second source of truth that
  drifts from the plans the first time an agent forgets, and one more
  thing to review.
- A local web server with live updates: a process to start and stop, a
  port, and dependencies, for a page that changes a few times an hour.
- Reading CI through an API or a command-line client: tool-specific and
  needs the network and credentials. Left out of the first version.
- A separate commit for each `started` line: twice as many commits for no
  gain, since the page reads the working tree.
- Approval lines added to the domain and decision files so every stage
  has one: a change to the templates of projects already running, for a
  nuance the page can state in one sentence.

## Consequences

- The page is only as good as the documents. It relies on the forms the
  templates give (`Status:` lines, numbered checkbox tasks, criterion
  identifiers in tasks and commits). What it cannot parse is shown with
  less detail, never as an error.
- It sees one working tree. Work on a branch checked out elsewhere
  appears only through its commits, once fetched.
- "Built" trusts what plans and commits claim; it is not a test result.
  "Proved" trusts the `Proved by:` line; review checks that the test
  exists and would fail.
