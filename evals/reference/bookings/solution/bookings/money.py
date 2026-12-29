"""Amounts, in whole cents."""

from decimal import ROUND_HALF_UP, Decimal


def cents(amount: Decimal) -> int:
    """Round an amount in cents to a whole number, a half upwards.

    Args:
        amount: The exact amount.

    Returns:
        The rounded amount.
    """
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def price(rate: int, seconds: float, share: Decimal = Decimal(1)) -> int:
    """Price of a stay.

    Args:
        rate: Cents per hour.
        seconds: Length of the stay.
        share: The part of the price that is owed. It is applied before rounding (BR-4).

    Returns:
        The price in cents.
    """
    return cents(Decimal(rate) * Decimal(seconds) * share / Decimal(3600))
