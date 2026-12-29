"""Figures for the owner of the rooms."""

from datetime import datetime

from bookings.periods import overlap, to_utc
from bookings.store import Store


def occupied_hours(store: Store, room: str, start: datetime, end: datetime) -> float:
    """Hours a room is occupied within a period.

    Args:
        store: The data.
        room: The room.
        start: Start of the period.
        end: End of the period.

    Returns:
        The hours.
    """
    return sum(overlap(to_utc(start), to_utc(end), datetime.fromisoformat(b["start"]), datetime.fromisoformat(b["end"]))
               for b in store.data["bookings"] if b["room"] == room)


def owed(store: Store, member: str) -> int:
    """What a member owes for all their bookings.

    Args:
        store: The data.
        member: The member.

    Returns:
        The amount in cents.
    """
    return sum(b["price"] for b in store.data["bookings"] if b["member"] == member)
