# Architecture: <name>

Last structural change: <plan or change, and date>

For someone opening this code for the first time: read this page, then the
files under "Where to start reading". Keep each section to one screen;
detail belongs in the code and in the decision records. The `build`
workflow updates this page in the same commit as a change of structure,
`review` compares it with the change, and the check command verifies the
links, the paths and the Map.

## In one paragraph

What the system does, for whom, and the two or three ideas that explain
its shape.

## Context

Who uses the system and which outside systems it talks to.

```mermaid
flowchart LR
    user([A user role]) --> system[This system]
    system --> outside[(An outside system)]
```

## Building blocks

The parts of the system. An arrow means "may depend on"; what has no arrow
is forbidden.

```mermaid
flowchart TB
    api[API] --> services[Services]
    services --> domain[Domain]
```

## Map

One row per folder a newcomer needs to know, the path in backticks. Checked
automatically: every path exists, and a folder beside a listed one is
listed too. `Human reads` is `yes` for a path whose every change a person
reads line by line: typically authentication, money, public interfaces and
migrations.

| Path | What lives there | Open first | Human reads |
|------|------------------|------------|-------------|

## Data

The main entities and how they relate. Not every column: the shape.

```mermaid
erDiagram
    ORDER ||--o{ ORDER_LINE : contains
```

## Main flows

One sequence diagram per flow that matters, three at most.

```mermaid
sequenceDiagram
    actor User
    User->>API: request
    API->>Service: use case
    Service-->>API: result
```

## Where to start reading

Five files at most, in the order to read them, each with one line on why.

## Decisions that shape it

| Decision record | What it explains |
|-----------------|------------------|
