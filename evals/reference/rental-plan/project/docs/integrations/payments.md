# Contract: payment provider

Status: approved on 2025-07-08

Card payments for invoices. We create a payment page and send the user to
it; the provider calls back with the result.

| Call | What it does |
|---|---|
| `POST /pages` | amount, currency, our invoice number; answers with an address |
| callback | `paid`, `refused` or `expired`, signed |

- A callback may come twice, and before the user is back.
- An unsigned callback is ignored and logged.
