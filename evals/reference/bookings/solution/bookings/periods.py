"""Time arithmetic. Times are kept as ISO strings in UTC; a period includes its start and not its end."""

from datetime import datetime, timezone

from bookings.errors import InvalidPeriod


def to_utc(moment: datetime) -> datetime:
    """Convert a time to UTC.

    Args:
        moment: A time with a time zone.

    Returns:
        The same instant in UTC.

    Raises:
        InvalidPeriod: The time has no time zone.
    """
    if moment.tzinfo is None:
        raise InvalidPeriod("a time needs a time zone")
    return moment.astimezone(timezone.utc)


def overlap(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> float:
    """Hours two periods have in common.

    Args:
        start_a: Start of the first period.
        end_a: End of the first period.
        start_b: Start of the second period.
        end_b: End of the second period.

    Returns:
        The hours in common; 0 for periods that only touch.
    """
    return max(0.0, (min(end_a, end_b) - max(start_a, start_b)).total_seconds() / 3600)
