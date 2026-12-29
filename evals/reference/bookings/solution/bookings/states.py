"""What a stored booking means at a given moment. A row without a state is a booking, as in the first version."""

from datetime import datetime, timedelta

HOLD = timedelta(minutes=15)


def expired(row: dict, now: datetime) -> bool:
    """Whether a row is a hold whose time is over.

    Args:
        row: The stored booking.
        now: The current time.

    Returns:
        True from the fifteenth minute on.
    """
    return row.get("state") == "held" and now >= datetime.fromisoformat(row["expires"])


def occupies(row: dict, now: datetime) -> bool:
    """Whether a row keeps its room, in the glossary's meaning.

    Args:
        row: The stored booking.
        now: The current time.

    Returns:
        False for a cancelled booking and an expired hold.
    """
    return row.get("state") != "cancelled" and not expired(row, now)
