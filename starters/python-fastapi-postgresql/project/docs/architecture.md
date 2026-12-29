# Architecture: starter-app

Last structural change: created from the starter

For someone opening this code for the first time: read this page, then the
files under "Where to start reading". The `build` workflow updates this page
in the same commit as a change of structure; the check command verifies the
links, the paths and the Map.

## In one paragraph

A web service that stores items and lists them. Its business rules are plain
Python that knows neither the web nor the database; everything outside is
reached through an adapter, chosen in one module. Every route is closed unless
someone decides otherwise. The image that passed CI is the one that runs.

## Context

```mermaid
flowchart LR
    caller([A caller with the token]) --> proxy[Proxy] --> system[starter-app]
    system --> db[(PostgreSQL)]
    monitor[Monitor] -->|reads figures| system
    issues[GitHub issues] -.->|twice an hour, asks for alerts| monitor
```

## Building blocks

An arrow means "may depend on"; what has no arrow is forbidden, and
`lint-imports` fails on it.

```mermaid
flowchart TB
    api[api] --> services[services]
    api --> wiring[wiring]
    api --> domain[domain]
    wiring --> services
    wiring --> adapters[adapters]
    services --> domain
    adapters --> domain
```

## Map

| Path | What lives there | Open first | Human reads |
|------|------------------|------------|-------------|
| `backend/app/api` | routes, their shapes, access control, error mapping | `backend/app/api/app.py` | yes |
| `backend/app/services` | use cases, and the protocols of the adapters they need | `backend/app/services/items.py` | no |
| `backend/app/domain` | business rules in plain Python | `backend/app/domain/items.py` | no |
| `backend/app/adapters` | one package per outside system | `backend/app/adapters/db/items.py` | no |
| `backend/migrations` | every change of the schema | `backend/migrations/versions/0001_items.py` | yes |
| `backend/tests` | tests, one file per layer | `backend/tests/test_api.py` | no |
| `deploy` | the environment, the proxy, the alert rules, and the script that verifies a build, deploys and rolls back | `deploy/release.py` | yes |
| `tools` | the check command, a local run, the build record, the rehearsal, alerts to issues, the queue for triage, merges under light approval | `tools/check.py` | no |
| `docs` | why, what and how it was decided | `docs/spec.md` | no |

## Data

```mermaid
erDiagram
    ITEM {
        uuid id
        text name
        timestamptz created_at
    }
```

## Main flows

```mermaid
sequenceDiagram
    actor Caller
    Caller->>API: POST /items with the token
    API->>ItemService: create(name)
    ItemService->>Item: check its rules
    ItemService->>PostgresItemStore: add(item)
    API-->>Caller: 201 and the item
```

From a merge to staging:

```mermaid
sequenceDiagram
    actor Person
    Person->>CI: merge
    CI->>CI: check, build once, list components, rehearse deploy and rollback
    CI->>CI: sign the build record, in a job of its own
    CI->>Staging: the same image and its record, over SSH
    Staging->>Staging: verify the record, migrate, start it beside the old version
    Staging->>Staging: give it a share of the callers, if asked, and watch its alerts
    Staging-->>CI: in service, or the previous version kept
```

The proxy (`deploy/proxy/default.conf`) is the only way in. `deploy/release.py`
tells it which version answers: `app`, in service, or `next`, being tried.

From an alert to work: the monitor compares the application's figures
(`backend/app/metrics.py`) with `deploy/alerts.yml`; the workflow **Alerts**
asks it over SSH and `tools/alert_issues.py` opens one issue per alert.

## Where to start reading

1. `backend/app/domain/items.py`: the entity and its rules
2. `backend/app/services/items.py`: a use case and its protocol
3. `backend/app/wiring.py`: where real adapters are chosen
4. `backend/app/api/app.py`: how a request comes in
5. `deploy/release.py`: how a version goes into service

## Decisions that shape it

| Decision record | What it explains |
|-----------------|------------------|
| [0001](decisions/0001-starter.md) | what came with the starter, and what is still to prove |
