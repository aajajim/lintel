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


class AlreadyCancelled(BookingError):
    """The booking was cancelled before."""


class HoldExpired(BookingError):
    """The 15 minutes of the hold are over."""


class LimitReached(BookingError):
    """The member would have more open bookings and holds than fair use allows."""


class NotHeld(BookingError):
    """Only a hold can be confirmed."""


class NotYours(BookingError):
    """The booking belongs to another member."""


class TooLate(BookingError):
    """The booking has started."""
