"""What a member can do: add rooms, book, look at a day."""

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bookings.errors import (
    AlreadyCancelled,
    HoldExpired,
    InvalidPeriod,
    LimitReached,
    NotHeld,
    NotYours,
    RoomTaken,
    TooLate,
    UnknownBooking,
    UnknownRoom,
)
from bookings.money import price
from bookings.periods import overlap, to_utc
from bookings.states import HOLD, expired, occupies
from bookings.store import Store

NOTICE = timedelta(hours=24)
LIMIT = 4


class Service:
    """The bookings of a set of rooms.

    Attributes:
        store: Where the data is kept.
    """

    def __init__(self, store: Store, clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> None:
        """Create the service.

        Args:
            store: Where the data is kept.
            clock: Gives the current time, with a time zone.
        """
        self.store = store
        self._clock = clock

    def add_room(self, name: str, rate: int, zone: str = "UTC") -> None:
        """Add a room, or change the rate or zone of one.

        Args:
            name: The room.
            rate: Cents per hour for bookings made from now on.
            zone: The IANA time zone the room is in.
        """
        with self.store.change() as data:
            data["rooms"][name] = {"rate": rate, "zone": zone}

    def book(self, room: str, member: str, start: datetime, end: datetime) -> int:
        """Book a room.

        Args:
            room: The room.
            member: Who books.
            start: The first moment of the stay.
            end: The moment the room is free again.

        Returns:
            The number of the booking.

        Raises:
            UnknownRoom: There is no such room.
            InvalidPeriod: The period is empty, reversed, in the past or without a time zone.
            RoomTaken: The room is occupied for part of the period.
        """
        with self.store.change() as data:
            self._fair(data, member)
            return self._add(data, room, member, start, end, "booked", {})

    def hold(self, room: str, member: str, start: datetime, end: datetime) -> int:
        """Keep a room for 15 minutes while the member decides.

        Args:
            room: The room.
            member: Who it is held for.
            start: The first moment of the stay.
            end: The moment the room is free again.

        Returns:
            The number of the hold, and of the booking it may become.

        Raises:
            BookingError: As for `book`.
        """
        with self.store.change() as data:
            self._fair(data, member)
            expires = to_utc(self._clock()) + HOLD
            return self._add(data, room, member, start, end, "held", {"state": "held", "expires": expires.isoformat()})

    def book_weekly(self, room: str, member: str, start: datetime, end: datetime, weeks: int) -> list[int]:
        """Book a room at the same time on its wall clock every week, all or nothing.

        Args:
            room: The room.
            member: Who books.
            start: The first moment of the first stay.
            end: The end of the first stay.
            weeks: How many weeks.

        Returns:
            The numbers of the bookings, in order of time.

        Raises:
            BookingError: As for `book`, for any of the weeks; `InvalidPeriod` for fewer than one.
        """
        if weeks < 1:
            raise InvalidPeriod("at least one week")
        with self.store.change() as data:
            if room not in data["rooms"]:
                raise UnknownRoom(room)
            first, last = to_utc(start), to_utc(end)
            self._fair(data, member)
            return [self._add(data, room, member, first + timedelta(weeks=n), last + timedelta(weeks=n), "booked", {})
                    for n in range(weeks)]

    def confirm(self, number: int, member: str) -> None:
        """Turn a hold into a booking.

        Args:
            number: The number of the hold.
            member: Who asks.

        Raises:
            UnknownBooking: No booking has that number.
            NotYours: It belongs to another member.
            NotHeld: It is not a hold.
            HoldExpired: Its 15 minutes are over.
        """
        with self.store.change() as data:
            row = self._own(data, number, member)
            if row.get("state") != "held":
                raise NotHeld(str(number))
            if expired(row, self._clock()):
                raise HoldExpired(str(number))
            del row["state"], row["expires"]

    def cancel(self, number: int, member: str) -> int:
        """Cancel a booking or a hold.

        Args:
            number: The number of the booking.
            member: Who asks.

        Returns:
            What is owed for it, in cents: half the price without 24 hours of notice.

        Raises:
            UnknownBooking: No booking has that number.
            NotYours: It belongs to another member.
            AlreadyCancelled: It was cancelled before.
            TooLate: It has started.
        """
        with self.store.change() as data:
            row = self._changeable(self._own(data, number, member))
            late = _time(row["start"]) - self._clock() < NOTICE
            row["fee"] = row["price"] // 2 if late and row.get("state") != "held" else 0
            row["state"] = "cancelled"
            self._note(data, "cancelled", number, member)
            return row["fee"]

    def move(self, number: int, member: str, start: datetime, end: datetime) -> None:
        """Move a booking or a hold to another period, at the agreed rate.

        Args:
            number: The number of the booking.
            member: Who asks.
            start: The new start.
            end: The new end.

        Raises:
            BookingError: As for `book` and `cancel`; `HoldExpired` for a hold whose time is over.
        """
        with self.store.change() as data:
            row = self._changeable(self._find(data, number))
            if expired(row, self._clock()):
                raise HoldExpired(str(number))
            start, end = self._free(data, row["room"], start, end, number)
            rate = data["rooms"][row["room"]]["rate"]
            row.update(start=start.isoformat(), end=end.isoformat(), rate=rate,
                       price=price(rate, (end - start).total_seconds()))
            self._note(data, "moved", number, member)

    def get(self, number: int) -> dict:
        """Read one booking.

        Args:
            number: The number of the booking.

        Returns:
            A copy of the booking.

        Raises:
            UnknownBooking: No booking has that number.
        """
        for booking in self.store.data["bookings"]:
            if booking["number"] == number:
                return dict(booking)
        raise UnknownBooking(str(number))

    def day(self, room: str, day: date) -> list[int]:
        """List what occupies a room on a day, in order of time.

        Args:
            room: The room.
            day: The day, in the room's own time zone.

        Returns:
            The numbers of the bookings.

        Raises:
            UnknownRoom: There is no such room.
        """
        if room not in self.store.data["rooms"]:
            raise UnknownRoom(room)
        zone = ZoneInfo(self.store.data["rooms"][room]["zone"])
        first = datetime(day.year, day.month, day.day, tzinfo=zone)
        after = day + timedelta(days=1)
        last = datetime(after.year, after.month, after.day, tzinfo=zone)
        now = self._clock()
        found = [b for b in self.store.data["bookings"]
                 if b["room"] == room and occupies(b, now) and overlap(to_utc(first), to_utc(last), _time(b["start"]), _time(b["end"]))]
        return [b["number"] for b in sorted(found, key=lambda b: b["start"])]

    def _add(self, data: dict, room: str, member: str, start: datetime, end: datetime, event: str, extra: dict) -> int:
        """Record a new booking or hold, if the room and the member allow it.

        Args:
            data: The data being changed.
            room: The room.
            member: Who it is for.
            start: The first moment of the stay.
            end: The moment the room is free again.
            event: What the journal says.
            extra: Fields of the row beyond those of a booking.

        Returns:
            Its number.

        Raises:
            UnknownRoom: There is no such room.
        """
        if room not in data["rooms"]:
            raise UnknownRoom(room)
        start, end = self._free(data, room, start, end, None)
        rate = data["rooms"][room]["rate"]
        number = len(data["bookings"]) + 1
        data["bookings"].append({
            "number": number, "room": room, "member": member, "start": start.isoformat(), "end": end.isoformat(),
            "rate": rate, "price": price(rate, (end - start).total_seconds()), **extra,
        })
        self._note(data, event, number, member)
        return number

    def _fair(self, data: dict, member: str) -> None:
        """Check that a member may have one more open booking or hold.

        Args:
            data: The data being changed.
            member: Who asks.

        Raises:
            LimitReached: The member has as many open ones as fair use allows.
        """
        now = self._clock()
        if sum(b["member"] == member and occupies(b, now) and _time(b["end"]) > now for b in data["bookings"]) >= LIMIT:
            raise LimitReached(member)

    def _free(self, data: dict, room: str, start: datetime, end: datetime, itself: int | None) -> tuple[datetime, datetime]:
        """Check that a period is valid and the room not occupied in it.

        Args:
            data: The data being changed.
            room: The room.
            start: The first moment.
            end: The moment after the last.
            itself: The booking that is being moved, which is not in its own way.

        Returns:
            The start and the end in UTC.

        Raises:
            InvalidPeriod: The period is empty, reversed, in the past or without a time zone.
            RoomTaken: The room is occupied for part of the period.
        """
        start, end, now = to_utc(start), to_utc(end), self._clock()
        if end <= start or start < now:
            raise InvalidPeriod("the end must follow the start, and the start must not be past")
        for other in data["bookings"]:
            if (other["room"] == room and other["number"] != itself and occupies(other, now)
                    and overlap(start, end, _time(other["start"]), _time(other["end"]))):
                raise RoomTaken(room)
        return start, end

    def _find(self, data: dict, number: int) -> dict:
        """Find a stored row.

        Args:
            data: The data being changed.
            number: The number of the booking.

        Returns:
            The stored row itself.

        Raises:
            UnknownBooking: No booking has that number.
        """
        for row in data["bookings"]:
            if row["number"] == number:
                return row
        raise UnknownBooking(str(number))

    def _own(self, data: dict, number: int, member: str) -> dict:
        """Find the row a member asks to change.

        Args:
            data: The data being changed.
            number: The number of the booking.
            member: Who asks.

        Returns:
            The stored row itself.

        Raises:
            NotYours: It belongs to another member.
        """
        row = self._find(data, number)
        if row["member"] != member:
            raise NotYours(str(number))
        return row

    def _changeable(self, row: dict) -> dict:
        """Check that a row can still be cancelled or moved.

        Args:
            row: The stored row.

        Returns:
            The same row.

        Raises:
            AlreadyCancelled: It was cancelled before.
            TooLate: It has started.
        """
        if row.get("state") == "cancelled":
            raise AlreadyCancelled(str(row["number"]))
        if self._clock() >= _time(row["start"]):
            raise TooLate(str(row["number"]))
        return row

    def _note(self, data: dict, event: str, number: int, member: str) -> None:
        """Add a line to the journal.

        Args:
            data: The data being changed.
            event: What happened, in the past tense.
            number: The booking.
            member: Who did it.
        """
        data["journal"].append({"at": to_utc(self._clock()).isoformat(), "event": event, "booking": number, "member": member})


def _time(text: str) -> datetime:
    """Read a stored time.

    Args:
        text: The time in ISO form.

    Returns:
        The time.
    """
    return datetime.fromisoformat(text)
