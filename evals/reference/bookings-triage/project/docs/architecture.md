# Architecture: Bookings

Last structural change: plan 0003

## In one paragraph

A library. `Service` is what a caller uses to book; it changes the data
only through `Store.change()`, which is all or nothing. `reports` reads the
same data and gives figures.

## Building blocks

```mermaid
flowchart TB
    caller([caller]) --> service[service]
    caller --> reports[reports]
    service --> money[money]
    service --> periods[periods]
    service --> states[states]
    reports --> states
    reports --> periods
    service --> store[(store: memory or a JSON file)]
    reports --> store
```

## Map

| Path | What lives there | Open first | Human reads |
|------|------------------|------------|-------------|
| `bookings` | the library | `bookings/service.py` | yes |
| `tests` | its tests | | |
| `tools` | the check command | | |
| `ops` | what the monitor watches | `ops/alerts.yml` | |
| `docs/` | spec, plans and domain | `docs/spec.md` | |
