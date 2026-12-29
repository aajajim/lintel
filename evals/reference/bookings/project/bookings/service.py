"""What a member can do: add rooms, book, look at a day."""

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bookings.errors import InvalidPeriod, RoomTaken, UnknownBooking, UnknownRoom
from bookings.money import price
from bookings.periods import overlap, to_utc
from bookings.store import Store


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
            if room not in data["rooms"]:
                raise UnknownRoom(room)
            start, end = to_utc(start), to_utc(end)
            if end <= start or start < self._clock():
                raise InvalidPeriod("the end must follow the start, and the start must not be past")
            for other in data["bookings"]:
                if other["room"] == room and overlap(start, end, _time(other["start"]), _time(other["end"])):
                    raise RoomTaken(room)
            rate = data["rooms"][room]["rate"]
            number = len(data["bookings"]) + 1
            data["bookings"].append({
                "number": number, "room": room, "member": member, "start": start.isoformat(), "end": end.isoformat(),
                "rate": rate, "price": price(rate, (end - start).total_seconds()),
            })
            self._note(data, "booked", number, member)
            return number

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
        found = [b for b in self.store.data["bookings"]
                 if b["room"] == room and overlap(to_utc(first), to_utc(last), _time(b["start"]), _time(b["end"]))]
        return [b["number"] for b in sorted(found, key=lambda b: b["start"])]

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
