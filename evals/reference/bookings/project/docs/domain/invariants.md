# Invariants

| # | Invariant | Enforced by |
|---|-----------|-------------|
| 1 | No two bookings or holds occupy a room at the same moment | `tests/test_bookings.py` |
| 2 | A refused request changes nothing, the journal included | `Store.change()` |
| 3 | Every change to a booking or a hold leaves exactly one journal line, naming the booking and who did it | not yet enforced |
| 4 | Every list and every figure counts a room as occupied by the glossary's meaning, and by no other | not yet enforced |
| 5 | A data file written by an earlier version opens and means what it meant | not yet enforced |
| 6 | A booking's number is never given to another | not yet enforced |
