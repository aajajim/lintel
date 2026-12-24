# Example of an architecture page

What `docs/architecture.md` looks like once filled in, for an invented
project: a small shop with a Python back end, a React front end, a
PostgreSQL database and a card payment provider. The template is
`core/templates/docs/architecture.md`; in a project the page lives at
`docs/architecture.md`.

---

# Architecture: Sample shop

Last structural change: plan 0004 (payments), 2026-03-12

## In one paragraph

Buyers browse a catalogue, fill a basket and pay by card; staff manage the
catalogue and see orders. Three ideas explain the shape: all business
rules live in `domain` and know nothing of the web or the database; each
outside system is reached through one adapter; an order is never deleted,
only cancelled.

## Context

```mermaid
flowchart LR
    buyer([Buyer]) --> shop[Sample shop]
    staff([Staff]) --> shop
    shop --> psp[(Card payment provider)]
    shop --> mail[(E-mail service)]
```

## Building blocks

An arrow means "may depend on"; what has no arrow is forbidden.

```mermaid
flowchart TB
    web[Front end: pages and components] --> api[API: routes and schemas]
    api --> services[Services: use cases]
    api --> wiring[Wiring]
    wiring --> services
    wiring --> adapters[Adapters: database, payments, e-mail]
    services --> domain[Domain: entities and rules]
    adapters --> domain
    adapters --> db[(PostgreSQL)]
```

## Map

| Path | What lives there | Open first | Human reads |
|------|------------------|------------|-------------|
| `frontend/src/features` | one folder per screen group: catalogue, basket, orders | `frontend/src/features/basket` | |
| `frontend/src/api` | typed client generated from the back-end schema | | |
| `backend/app/api` | HTTP routes, request and response schemas | `backend/app/api/orders.py` | yes |
| `backend/app/services` | one class per use case, and the protocols its adapters satisfy | `backend/app/services/place_order.py` | |
| `backend/app/domain` | `Order`, `Basket`, `Money`; every business rule | `backend/app/domain/order.py` | yes |
| `backend/app/adapters` | `db`, `payments`, `mail`: one package per outside system | | yes |
| `backend/migrations` | database migrations, in order | | yes |
| `docs/` | brief, domain, spec, decisions, plans | `docs/brief.md` | |

## Data

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ ORDER_LINE : contains
    PRODUCT ||--o{ ORDER_LINE : "is sold as"
    ORDER ||--o| PAYMENT : "is paid by"
```

## Main flows

Placing and paying an order:

```mermaid
sequenceDiagram
    actor Buyer
    Buyer->>API: confirm basket
    API->>PlaceOrder: basket, customer
    PlaceOrder->>Order: create, check stock and totals
    PlaceOrder->>OrderStore: save
    PlaceOrder->>PaymentGateway: charge
    PaymentGateway-->>PlaceOrder: accepted or refused
    PlaceOrder-->>API: order, paid or refused
    API-->>Buyer: confirmation or reason
```

## Where to start reading

1. `backend/app/domain/order.py`: what an order is and the rules it keeps.
2. `backend/app/services/place_order.py`: the main use case, end to end.
3. `backend/app/wiring.py`: which real adapter each service receives.
4. `backend/app/api/orders.py`: how the use case is exposed.
5. `frontend/src/features/basket`: the screen that calls it.

## Decisions that shape it

| Decision record | What it explains |
|-----------------|------------------|
| `docs/decisions/0002-orders-are-never-deleted.md` | why cancelling adds a state instead of removing a row |
| `docs/decisions/0005-payment-provider.md` | why payments go through one gateway protocol |
