# 0037: Setup is a file and a command

Date: 2026-12-29
Status: accepted

## Context

A new user met the installer's profile ids, a status page that said nothing
was waiting, and questions spread over several stages: the component library at
the skeleton, the hosting after that. Nothing said what a machine lacked. Each
project of a company answered the same questions again.

## Decision

- `scripts/start.py` asks once and writes `docs/setup.md`, a table a person can
  edit and an agent can read. It then calls `new_project.py` or `install.py`.
  Running it again applies the file.
- A company keeps a `setup.md` with the rows it decides, and its own profiles,
  in a folder it owns. Nothing about a company is in Lintel.
- The questions about profiles come from the profiles found, so a company's
  profile is offered with no change here. `profile.json` may say which commands
  it `needs` and which `design_systems` to propose.
- `ready.py` is installed in the project, since each machine needs it.
- `status.py` names the next step from the same documents as the rest.
- The model of an agent is set by the installer, by kind of agent. It is
  allowed for one coding tool only: each names models its own way.
- In a tool whose path rules do not hold for shell commands, a command outside
  a short list asks. It is not among the rules `check.py` requires, so projects
  in use are not broken.

## Alternatives considered

- An editor extension: a second product, for one editor, that a company may
  not allow. The coding tools already run in the editor.
- A local web application: a server, a port and dependencies, for questions
  asked once.
- Letting several databases share the `database` slot: `--add` replaces there,
  and `docs/stability.md` promises it. Other sources are named under
  `Other systems`, and each gets a contract from `/integrate`.

## Consequences

- An answer that is only recorded, such as the hosting, does nothing until
  `/skeleton` reads it.
- `docs/setup.md` and the manifest can disagree after `install.py --add`; the
  file wins the next time `start.py` runs. `/reprofile` updates both.
