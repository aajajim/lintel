# Architecture

One application (decision 0001). The code is not part of this exercise.

## Modules and what each offers

| Module | Functions others may call | Events it announces |
|---|---|---|
| `accounts` | `company_of(user)`, `sites_of(user)`, `roles_of(user)`, `add_company(...)`, `add_user(...)`, `remove_user(...)` | `CompanyAdded`, `UserRemoved` |
| `catalogue` | `search(text)`, `is_available(model, site, first, last) -> bool` | `ModelWithdrawn` |
| `orders` | `place(...)`, `change(...)`, `extend(rental, last_day, by)`, `off_hire(rental, day, by)`, `rentals_of(site)` | `OrderPlaced`, `RentalStarted`, `RentalExtended`, `RentalEnded` |
| `transport` | `plan(trip)`, `cancel(trip)`, `window_of(trip)`, `note_of(trip)` | `WindowAgreed`, `TripLate`, `MachineCollected` |
| `fleet` | `reserve(model, first, last)`, `free_machines(depot, model, day) -> int`, `set_state(machine, state, by)`, `inspection_expires(machine)` | `MachineReturned`, `MachinePassed` |
| `billing` | `price(order)`, `invoices_of(company)`, `pay_page(invoice)` | `InvoiceIssued`, `InvoicePaid` |
| `messages` | `send(user, kind, data)` | `MessageFailed` |

```mermaid
flowchart LR
    pages[Pages] --> orders & billing & accounts & catalogue
    catalogue --> fleet
    orders --> fleet & billing & transport
    transport --> carrier[(Carrier)]
    billing --> provider[(Payment provider)]
    messages --> texts[(Text messages)]
```

## Rules between modules

- No module reads another's tables; the check fails when one does.
- Pages call modules; modules never call pages.
- What happens in answer to an event can be repeated without harm.

## Map

| Path | What lives there | Open first | Human reads |
|------|------------------|------------|-------------|
| `docs` | the documents | `docs/spec/README.md` | no |
