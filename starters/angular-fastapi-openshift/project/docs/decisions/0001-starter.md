# 0001: Start from Lintel's Angular, Python and OpenShift starter

Date: the day the project was created
Status: accepted

## Context

The skeleton stage asks for the CI system, where the application runs, and each
choice a profile leaves open. The starter answers them so that the project
begins with a path that already works, inside a company's own platforms.

## Decision

- Screens: Angular with Angular Material. Forms are signal forms, which this
  version of Angular ships as stable.
- One image for the screens and the service, at one address: one thing to scan,
  to accept and to roll back, and no cross-site rule.
- Podman runs the finished application on a laptop, as `dev`, `uat` and
  `preprod`. Code is written outside containers.
- One description, `deploy/application.yaml`, for the laptop and for OpenShift.
- Migrations run before the new version, by themselves, with the owner's
  password that the application never has.
- Jenkins calls the commands a person can run. What belongs to the company is
  in `deploy/company.json` and `deploy/environments.json`.
- Production receives a package of files, for the tool the company deploys with.
- One access code guards everything, until `auth/oidc` replaces it.

## Alternatives considered

- Two images, one for a web server: one more base image to have approved and
  updated, and two versions that can differ.
- Helm or Kustomize: a tool more to install, for a handful of names to fill in.
- A Compose file on the laptop: a second description, which would drift from
  the one that goes to production.

## Consequences

- Python also serves the files of the screens. That is enough for an internal
  application; put a cache in front for a large public.
- Two versions share one database during a deployment, so each migration must
  keep the version before working: add first, remove in a later release.
- A rollback leaves the database as it is.

To use another design system: replace `frontend/src/app/theme/`, the
components imported from `@angular/material`, and the package in
`frontend/package.json`.

Open, for the `skeleton` workflow to close:

- Replace the entity `Item` with the first entity of the spec.
- Prove each guardrail once in this project, the coding tools' included.
- Follow [company.md](../company.md) up to a first version on the test project,
  and roll it back once.
- Connect the company's sign-in, monitoring and design system.
- Have the production database backed up, and one backup restored.
