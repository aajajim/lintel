"""Figures for the owner of the rooms."""

from datetime import datetime, timezone

from bookings.periods import overlap, to_utc
from bookings.states import occupies
from bookings.store import Store


def occupied_hours(store: Store, room: str, start: datetime, end: datetime, now: datetime | None = None) -> float:
    """Hours a room is occupied within a period.

    Args:
        store: The data.
        room: The room.
        start: Start of the period.
        end: End of the period.
        now: The current time, by which holds expire; read from the clock when left out.

    Returns:
        The hours.
    """
    now = now or datetime.now(timezone.utc)
    return sum(overlap(to_utc(start), to_utc(end), datetime.fromisoformat(b["start"]), datetime.fromisoformat(b["end"]))
               for b in store.data["bookings"] if b["room"] == room and occupies(b, now))


def owed(store: Store, member: str) -> int:
    """What a member owes for all their bookings.

    Args:
        store: The data.
        member: The member.

    Returns:
        The amount in cents.
    """
    return sum({"held": 0, "cancelled": b.get("fee", 0)}.get(b.get("state", ""), b["price"]) for b in store.data["bookings"] if b["member"] == member)
