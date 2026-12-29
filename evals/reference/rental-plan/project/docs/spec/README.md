# Spec: Yard

Status: approved on 2026-03-02
Brief: `docs/brief.md`

One file per area. Rules cited as `BR-n` are in `docs/domain/rules.md`.

## Areas

| Area | File | Prefix | Status | What it covers |
|------|------|--------|--------|----------------|
| Accounts | `docs/spec/accounts.md` | `ACC` | approved | companies, users, roles, sign-in |
| Catalogue | `docs/spec/catalogue.md` | `CAT` | approved | models, availability |
| Orders | `docs/spec/orders.md` | `ORD` | approved | orders, extensions, off-hire |
| Transport | `docs/spec/transport.md` | `TRA` | approved | deliveries and collections |
| Fleet | `docs/spec/fleet.md` | `FLE` | approved | machines, workshop, inspections |
| Billing | `docs/spec/billing.md` | `BIL` | approved | rates, invoices, payments |
| Messages | `docs/spec/messages.md` | `MSG` | approved | e-mail and text messages |
| Self-service | `docs/spec/self-service.md` | `SELF` | approved | what companies do on their own |

## Users and roles

| Role | Can see | Can do |
|------|---------|--------|
| site manager | the sites they are named for | order, change and end rentals there |
| buyer | the company | order for any site |
| accounts | the company's money | receive and dispute invoices |
| administrator | the company's users | manage users |
| desk | everything at a depot | everything at a depot |
| workshop | machines | move machines through the workshop |

## Security

Sign-in with a password and a second factor for `accounts` and
`administrator`. Every read is limited to the user's company.

## Quality

Pages answer within one second. Available from 05:00 to 22:00.

## Boundaries

- Always: record who changed what.
- Ask first: a new outside service.
- Never: a module reading another module's tables.

## Slices

| # | What the user can do | Criteria |
|---|----------------------|----------|
| 1 | The desk keeps companies and users | AC-ACC-1 to AC-ACC-9 |
| 2 | The desk keeps models and machines | AC-CAT-1 to AC-CAT-6, AC-FLE-1 to AC-FLE-5 |
| 3 | The desk takes orders | AC-ORD-1 to AC-ORD-11 |
| 4 | Drivers deliver and collect | AC-TRA-1 to AC-TRA-9 |
| 5 | The workshop keeps machines fit | AC-FLE-6 to AC-FLE-12 |
| 6 | Invoices go out and are paid | AC-BIL-1 to AC-BIL-12 |
| 7 | People are kept informed | AC-MSG-1 to AC-MSG-6 |
| 8 | Companies help themselves | AC-SELF-1 to AC-SELF-14 |

## Non-goals

Sale of machines, private persons, other countries.
