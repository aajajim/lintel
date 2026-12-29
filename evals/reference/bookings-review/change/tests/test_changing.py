"""Slice 2: cancelling, holding, moving, weekly bookings, fair use."""

import unittest
from datetime import datetime, timedelta, timezone

from bookings import (
    AlreadyCancelled,
    HoldExpired,
    InvalidPeriod,
    LimitReached,
    NotHeld,
    NotYours,
    RoomTaken,
    Service,
    Store,
    TooLate,
)
from bookings.reports import occupied_hours, owed

NOW = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)


def at(day: int, hour: int) -> datetime:
    """A time in March 2026, UTC."""
    return datetime(2026, 3, day, hour, tzinfo=timezone.utc)


class ChangingTests(unittest.TestCase):
    """Criteria AC-7 to AC-15."""

    def setUp(self) -> None:
        self.now = NOW
        self.store = Store()
        self.service = Service(self.store, lambda: self.now)
        self.service.add_room("Oak", 1000)

    def test_ac_7_cancel_charges_by_notice_and_frees_the_room(self) -> None:
        self.service.book("Oak", "ana", at(5, 9), at(5, 10))
        self.service.book("Oak", "ana", at(3, 7), at(3, 8))
        self.assertEqual(self.service.cancel(1, "ana"), 0)
        self.assertEqual(self.service.cancel(2, "ana"), 500)
        self.assertEqual(owed(self.store, "ana"), 500)
        self.assertEqual(occupied_hours(self.store, "Oak", at(2, 0), at(9, 0)), 0)
        self.service.book("Oak", "ben", at(5, 9), at(5, 10))

    def test_ac_8_too_late_or_already_cancelled(self) -> None:
        self.service.book("Oak", "ana", at(3, 9), at(3, 10))
        self.service.book("Oak", "ana", at(4, 9), at(4, 10))
        self.service.cancel(2, "ana")
        with self.assertRaises(AlreadyCancelled):
            self.service.cancel(2, "ana")
        with self.assertRaises(AlreadyCancelled):
            self.service.move(2, "ana", at(6, 9), at(6, 10))
        self.now = at(3, 9)
        with self.assertRaises(TooLate):
            self.service.cancel(1, "ana")
        with self.assertRaises(TooLate):
            self.service.move(1, "ana", at(6, 9), at(6, 10))

    def test_ac_9_a_hold_keeps_the_room_and_costs_nothing(self) -> None:
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        with self.assertRaises(RoomTaken):
            self.service.book("Oak", "ben", at(3, 9), at(3, 10))
        self.assertEqual(owed(self.store, "ana"), 0)

    def test_ac_10_confirm_in_time_or_not_at_all(self) -> None:
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.service.confirm(1, "ana")
        self.assertEqual(owed(self.store, "ana"), 1000)
        with self.assertRaises(NotHeld):
            self.service.confirm(1, "ana")
        self.service.hold("Oak", "ana", at(3, 11), at(3, 12))
        self.now = NOW + timedelta(minutes=16)
        with self.assertRaises(HoldExpired):
            self.service.confirm(2, "ana")

    def test_ac_11_move_prices_the_new_period(self) -> None:
        self.service.book("Oak", "ana", at(5, 9), at(5, 10))
        self.service.book("Oak", "ben", at(5, 12), at(5, 13))
        self.service.move(1, "ana", at(5, 9), at(5, 11))
        self.assertEqual(self.service.get(1)["price"], 2000)
        with self.assertRaises(RoomTaken):
            self.service.move(1, "ana", at(5, 11), at(5, 13))
        self.assertEqual(self.service.get(1)["price"], 2000)

    def test_ac_12_a_moved_hold(self) -> None:
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.service.move(1, "ana", at(3, 11), at(3, 12))
        self.assertIsNotNone(self.service.get(1))

    def test_ac_13_weekly(self) -> None:
        self.assertEqual(self.service.book_weekly("Oak", "ana", at(3, 9), at(3, 10), 3), [1, 2, 3])
        self.assertEqual(self.service.get(3)["start"], at(17, 9).isoformat())
        with self.assertRaises(RoomTaken):
            self.service.book_weekly("Oak", "ben", at(10, 9), at(10, 10), 2)
        self.assertEqual(len(self.store.data["bookings"]), 3)
        with self.assertRaises(InvalidPeriod):
            self.service.book_weekly("Oak", "ben", at(3, 9), at(3, 10), 0)

    def test_ac_14_fair_use(self) -> None:
        for day in range(4):
            self.service.book("Oak", "ana", at(5 + day, 9), at(5 + day, 10))
        with self.assertRaises(LimitReached):
            self.service.book("Oak", "ana", at(3, 9), at(3, 10))
        with self.assertRaises(LimitReached):
            self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.service.cancel(1, "ana")
        self.service.book("Oak", "ana", at(3, 9), at(3, 10))

    def test_ac_15_only_its_member(self) -> None:
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        with self.assertRaises(NotYours):
            self.service.confirm(1, "ben")
        with self.assertRaises(NotYours):
            self.service.cancel(1, "ben")


if __name__ == "__main__":
    unittest.main()
