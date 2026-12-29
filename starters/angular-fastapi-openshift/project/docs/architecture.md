# Architecture: starter-app

Last structural change: created from the starter

For someone opening this code for the first time: read this page, then the
files under "Where to start reading". The `build` workflow updates this page
in the same commit as a change of structure; the check command verifies the
links, the paths and the Map.

## In one paragraph

A web application that stores items and lists them. The screens are Angular;
the service is Python, and its business rules know neither the web nor the
database. One image holds both and answers at one address. The same image and
the same description of it run on a laptop with Podman and on OpenShift.

## Context

```mermaid
flowchart LR
    person([A person with the access code]) --> route[OpenShift route, with TLS] --> system[starter-app]
    system --> db[(PostgreSQL)]
    monitor[The platform's monitoring] -.->|may read figures| system
```

## Building blocks

An arrow means "may depend on"; what has no arrow is forbidden. `lint-imports`
fails on it in the service, ESLint in the screens.

```mermaid
flowchart TB
    subgraph screens
        features[features] --> shared[shared]
        features --> core[core]
        features --> client[api]
        core --> client
        core --> shared
    end
    subgraph service
        web[web] --> api[api]
        api --> services[services]
        api --> wiring[wiring]
        api --> domain[domain]
        wiring --> services
        wiring --> adapters[adapters]
        services --> domain
        adapters --> domain
    end
    client -->|HTTP, /api| web
```

## Map

| Path | What lives there | Open first | Human reads |
|------|------------------|------------|-------------|
| `frontend/src/app/features` | one folder per feature: its pages and its data | `frontend/src/app/features/items/pages/items.ts` | no |
| `frontend/src/app/core` | sign-in, for the whole application | `frontend/src/app/core/session.ts` | yes |
| `frontend/src/app/shared` | components used by several features | `frontend/src/app/shared/ui/notice.ts` | no |
| `frontend/src/app/api` | the one place that calls the service; types generated from its schema | `frontend/src/app/api/api.ts` | no |
| `frontend/src/app/theme` | colours, spaces and type sizes, and nowhere else | `frontend/src/app/theme/theme.scss` | no |
| `frontend/public` | files served as they are | `frontend/public/favicon.svg` | no |
| `frontend/e2e` | tests in a browser, accessibility included | `frontend/e2e/items.spec.ts` | no |
| `backend/app/api` | routes, their shapes, access control, error mapping | `backend/app/api/app.py` | yes |
| `backend/app/services` | use cases, and the protocols of the adapters they need | `backend/app/services/items.py` | no |
| `backend/app/domain` | business rules in plain Python | `backend/app/domain/items.py` | no |
| `backend/app/adapters` | one package per outside system | `backend/app/adapters/db/items.py` | no |
| `backend/migrations` | every change of the schema | `backend/migrations/versions/0001_items.py` | yes |
| `backend/tests` | tests, one file per layer | `backend/tests/test_api.py` | no |
| `deploy` | what runs on each environment, and the company's settings | `deploy/application.yaml` | yes |
| `tools` | check, run, the image, the environments | `tools/deploy.py` | no |
| `docs` | why, what and how it was decided | `docs/company.md` | no |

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
    actor Person
    Person->>Screens: type a name, Add item
    Screens->>Service: POST /api/items with the access code
    Service->>Item: check its rules
    Service->>PostgreSQL: add
    Service-->>Screens: 201 and the item, or the reason of the refusal
    Screens-->>Person: the item in the list, or the reason beside the field
```

From a change to production:

```mermaid
sequenceDiagram
    actor Person
    Person->>dev: up dev, try dev
    dev->>uat: the same image
    Person->>uat: accept it
    uat->>preprod: the same image, forward, back, forward
    Person->>Bitbucket: merge
    Bitbucket->>Jenkins: check, build once, scan, push
    Jenkins->>OpenShift: the test environment
    Jenkins->>Person: the package for production
```

`backend/app/web.py` is the only way in: it gives `/api/...` and `/health` to
the service, and any other address to the screens.

## Where to start reading

1. `backend/app/domain/items.py`: the entity and its rules
2. `backend/app/services/items.py`: a use case and its protocol
3. `backend/app/api/app.py`: how a request comes in
4. `frontend/src/app/features/items/pages/items.ts`: a screen, its form and its states
5. `deploy/application.yaml`: how it runs

## Decisions that shape it

| Decision record | What it explains |
|-----------------|------------------|
| [0001](decisions/0001-starter.md) | what came with the starter, and what is still to prove |
