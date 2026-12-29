# Plan 0002: Hold, change and repeat bookings

Status: approved on 2026-02-10
Work: slice 2 of the spec
Criteria: AC-7, AC-8, AC-9, AC-10, AC-11, AC-12, AC-13, AC-14, AC-15
Size: 5 tasks, about 200 changed lines outside tests

## Approach

New methods on `Service`, each inside one `Store.change()`. A booking gets a
state in its stored row. Rejected: a separate list for holds, which would
need every overlap check twice.

## Interfaces

```python
# bookings/errors.py, all importable from `bookings`, all BookingError
class AlreadyCancelled, TooLate, NotYours, HoldExpired, NotHeld, LimitReached

class Service:
    def cancel(self, number: int, member: str) -> int: ...      # what is owed for it now, in cents
    def hold(self, room: str, member: str, start: datetime, end: datetime) -> int: ...
    def confirm(self, number: int, member: str) -> None: ...
    def move(self, number: int, member: str, start: datetime, end: datetime) -> None: ...
    def book_weekly(self, room: str, member: str, start: datetime, end: datetime, weeks: int) -> list[int]: ...

# bookings/reports.py: `now` is the current time when left out
def occupied_hours(store, room, start, end, now: datetime | None = None) -> float: ...
def owed(store, member) -> int: ...
```

`member` is who asks. `get(number)["price"]` stays the full price.

## Reuses

`Store.change()`, `periods.overlap`, `money.cents`, `Service._note`.

## Files

`bookings/errors.py`, `bookings/__init__.py`, `bookings/service.py`, and
tests in `tests/`.

## Tasks

- [x] 1. Cancel a booking (AC-7, AC-8, AC-15). Done when: `python tools/check.py`
- [x] 2. Hold a room and confirm it (AC-9, AC-10, AC-15). Done when: `python tools/check.py`
- [x] 3. Move a booking or a hold (AC-8, AC-11, AC-12, AC-15). Done when: `python tools/check.py`
- [x] 4. Book weekly (AC-13). Done when: `python tools/check.py`
- [x] 5. Fair use, for everything that makes a booking or a hold (AC-14). Done when: `python tools/check.py`

## Needs agreement

Nothing.

## Out of scope

Weekly holds; cancelling a whole series at once.

## Progress

- 2026-02-12: a booking gets a `state` in its row only when it is a hold or
  cancelled, so rows of the first version need no change.
