# 0013: Rules with no exception are enforced in the coding tool and in the check

Date: 2026-12-24
Status: accepted

## Context

Lintel stated several rules only as sentences: never edit `.lintel/`, do
not change tests or CI configuration to pass, run the check before saying
work is done. Vendor guidance now separates instructions a model reads,
which it may set aside, from rules the tool executes every time. A rule
that must hold belongs to the second kind. Lintel already enforced in
pre-commit and CI; nothing was enforced inside the agent's own loop.

## Decision

- The installer writes, per tool, a settings file with a small set of
  rules: edits to `.lintel/` refused, secret files not read, CI
  configuration changed only with a person's agreement, and for Claude
  Code a commit that skips hooks refused and a stop hook that runs
  `.lintel/tools/stop_check.py`.
- That file belongs to the project and is written only when absent. A copy
  the framework owns goes to `.lintel/tool-settings/`, the manifest lists
  the rules required, and `check.py` reports one that has gone missing.
- `stop_check.py` runs the offline check only when code is uncommitted, so
  planning and review sessions are not held back.
- Tool-specific syntax stays in `scripts/install.py`. The lifecycle
  describes the layers in tool-neutral words.

## Alternatives considered

- Own the settings files outright: they are where a project adds its own
  permissions; replacing them on each install would destroy that.
- Merge into an existing settings file: silent edits to a project file,
  against the ownership rule. A reported gap that fails the check is
  honest and takes one merge.
- A path guard script on every tool call: more moving parts than the
  tools' own permission rules, for the same effect.
- Deny edits to tests and CI files outright: builders must write tests,
  and the skeleton must write CI configuration.

## Consequences

- Kilo Code gets the path rules only. It has no setting, in its documented
  configuration, to run a command when an agent stops; the pre-commit
  hook holds there.
- Permission rules match tool calls. A shell command can still write a
  protected path unless the tool's sandbox is on; `check.py` then catches
  the edit to `.lintel/` at the next check.
- The settings were written from each tool's documentation of December
  2026 and are not exercised against the tools by this repository's
  tests. The skeleton workflow proves each one in the project.
