# 0001: Start from Lintel's Python and PostgreSQL starter

Date: the day the project was created
Status: accepted

## Context

The skeleton stage asks for the CI system, where staging runs, and each choice
a profile leaves open. The starter answers them so that the project begins
with a path that already works.

## Decision

- GitHub Actions runs `check --full` and builds the image.
- Staging is one Linux machine with Docker Compose, reached over SSH. The
  image travels as a file, so no registry holds it and the machine needs no
  credential for one.
- A deployment needs a build record signed with an SSH key made for that only.
  The machine knows the public half, which a person puts there.
- A proxy is in front, so that two versions can run side by side.
- One API token guards every route but `/health`, until an auth profile
  replaces it.
- Prometheus watches the application from the same machine. GitHub Actions asks
  it for alerts over SSH and opens issues, so the machine holds no credential
  for GitHub.
- uv locks the dependencies; Alembic migrates; detect-secrets scans.

## Alternatives considered

- A hosted platform: less to maintain, but an account, a price and a way of
  rolling back that belong to one vendor, and that CI cannot rehearse.
- A registry: worth it with several machines. Change the two steps in
  `.github/workflows/staging.yml` that carry the file.

## Consequences

- CI rehearses the deployment and the rollback on every push, with the script
  staging uses.
- The monitor stops with its machine; the workflow then reports `NoAnswer`. An
  alert reaches a person within half an hour, more when GitHub is late.
- A deployment interrupts nobody, but two versions share one database for a
  while, and the machine needs the memory for both.
- Whoever holds the signing key, or can change CI on `main`, can sign a build.
- One machine means that its failure stops everything.

Open, for the `skeleton` workflow to close:

- Replace the entity `Item` with the first entity of the spec.
- Prove each guardrail once in this project, the coding tools' included.
- Give the service targets of the spec to `deploy/alerts.yml` and its test, and
  name that file in the spec's `Alert` column.
- Set up staging, deploy to it and roll back once. Offer it an image without
  its record, and see it refused.
- Back up the database before it holds data that matters.
