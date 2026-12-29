# 0020: A starter carries one working pipeline

Date: 2026-12-29
Status: accepted

## Context

Profiles describe conventions and checks but ship no configuration. Each
project's agent wrote its own CI, check command and deployment at the
skeleton stage, and each could get them wrong in its own way. The last two
exit checks of `skeleton`, a deployment and a rollback done once, were the
ones most easily left as an open item.

## Decision

- `starters/<name>/` holds a small working application with its pipeline.
  `scripts/new_project.py` copies it once, then runs the installer with the
  profiles it was built for. Every copied file belongs to the project; an
  update of Lintel never touches it.
- The first starter is Python, FastAPI and PostgreSQL. That back end is the
  only one with a profile, and PostgreSQL is the database its profile calls
  the default for a shared system. No front end: neither of the two is the
  default, and the pipeline does not depend on one.
- Its staging is one Linux machine with Docker Compose, reached over SSH from
  GitHub Actions. The script that deploys there is plain Python and also runs
  on a CI machine, so every push rehearses a deployment, a rollback and a
  failed deployment without an account anywhere.
- CI builds the image once and sends that file to staging, which is what
  `delivery/continuous` asks for.
- Lintel's own CI creates a fresh project from the starter and runs the same
  commands, so a change that breaks it is seen here.
- A starter holds no brief, spec or plan. Its one entity is a placeholder.
  It is the second exception, after `evals/reference/`, to the rule that no
  project lives in this repository.

## Alternatives considered

- Configuration files inside the stack profiles: a pipeline joins a back end,
  a database and a delivery target, so no single profile can own it.
- A hosted platform for staging: less to maintain, but an account, a price
  and a rollback that belong to one vendor and that CI cannot rehearse.
- SQLite: simpler, but its profile excludes concurrent writers, and it would
  leave the separate migration role and the real engine untested.
- Only a separate template repository: nothing would test it against a change
  of Lintel.

## Consequences

- The starter's locked dependencies and pinned actions age, and need updating
  here.
- A second stack needs a second starter; it can reuse `deploy/`.
- The rehearsal proves the release path on one machine. It does not prove the
  SSH step, nor that an older release runs on a newer schema.
