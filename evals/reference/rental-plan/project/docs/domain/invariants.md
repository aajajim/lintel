# Invariants

What must never be broken, in any state and by any path.

| # | Invariant | Enforced by |
|---|---|---|
| 1 | A machine is in one place at a time: at most one rental or reservation covers a day | exclusion constraint |
| 2 | A machine is `available`, `reserved`, `out`, `returned`, `in workshop` or `retired`, and moves only along the arrows in `docs/spec/fleet.md` | state check |
| 3 | An amount is whole cents and carries its currency | type |
| 4 | An invoice that has been issued is never changed, whatever changed since; it is corrected by a credit note and a new invoice | trigger |
| 5 | Invoice numbers of a year are consecutive and without gaps | sequence table |
| 6 | Every change to an order, a rental or an invoice records who made it and when | audit table |
| 7 | A user sees only what belongs to their own company | row policy |
| 8 | A moment is stored in UTC, a day in the calendar of the depot | type |
| 9 | A company has at least one administrator | constraint |
| 10 | An order line names a model, never a machine | type |
| 11 | A deposit is returned to the account it came from | payments module |
| 12 | A retired machine never comes back | state check |
