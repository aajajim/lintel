# Contract: the library as its callers see it

Status: approved on 2026-01-06

Python. Everything below is imported from `bookings`, but the two reports,
which are in `bookings.reports`. Nothing else is for callers.

```python
store = Store()                       # in memory; Store(path), a pathlib.Path, keeps the data in that file
service = Service(store, clock)       # clock: a function without arguments that returns the current time, with a time zone

service.add_room(name: str, rate: int, zone: str = "UTC")          # rate: cents per hour; calling it again changes the rate
service.book(room, member, start, end) -> int                      # the number of the booking
service.hold(room, member, start, end) -> int
service.confirm(number, member) -> None
service.cancel(number, member) -> int                              # what is owed for it now, in cents
service.move(number, member, start, end) -> None
service.book_weekly(room, member, start, end, weeks) -> list[int]  # start and end of the first one
service.get(number) -> dict                                        # number, room, member, start and end as ISO 8601 text, price in cents; other keys are internal
service.day(room, day: datetime.date) -> list[int]                 # numbers, in order of time

occupied_hours(store, room, start, end, now) -> float               # 0 for a room that does not exist
owed(store, member) -> int                                         # in cents
```

`member` is always who asks. Each error the spec names is a class exported
by `bookings`, and all of them derive from `BookingError`.
