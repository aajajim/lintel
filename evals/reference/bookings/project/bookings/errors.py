"""What can go wrong when booking a room."""


class BookingError(Exception):
    """Base of every refusal of this library."""


class InvalidPeriod(BookingError):
    """The end is not after the start, a time has no time zone, or the start is past."""


class RoomTaken(BookingError):
    """The room is occupied for part of the period."""


class UnknownRoom(BookingError):
    """No room has that name."""


class UnknownBooking(BookingError):
    """No booking has that number."""
