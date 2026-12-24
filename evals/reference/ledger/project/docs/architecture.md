# Architecture: Ledger

Last structural change: skeleton

## In one paragraph

A library that records balanced accounting entries in memory and answers
balance questions. One class, `Ledger`, holds the entries; values are
immutable.

## Building blocks

```mermaid
flowchart TB
    tests[tests] --> ledger[ledger package]
```

## Map

| Path | What lives there | Open first | Human reads |
|------|------------------|------------|-------------|
| `ledger` | the library | | yes |
| `tests` | its tests | | |
| `tools` | the check command | | |
| `docs/` | spec and plan | `docs/spec.md` | |
