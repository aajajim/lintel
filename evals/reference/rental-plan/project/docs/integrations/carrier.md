# Contract: carrier

Status: approved on 2025-08-26

Trips above our own capacity. HTTPS, JSON, one key per depot.

| Call | What it does |
|---|---|
| `POST /trips` | orders a trip: address, day, window, weight |
| `GET /trips/{id}` | state: `accepted`, `loaded`, `done`, `failed` |
| `DELETE /trips/{id}` | cancels it |

- A trip is ordered by 12:00 for the next working day.
- A trip can be cancelled until 16:00 on the working day before. Later, the
  call answers `409` and the trip is charged to us in full.
- Limit: 60 calls a minute. After `429` wait as long as the answer says.
- The same `Idempotency-Key` within 24 hours gives the same trip.
