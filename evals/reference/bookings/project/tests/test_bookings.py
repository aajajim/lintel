"""Slice 1: booking a room, a day's list, the figures."""

import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from bookings import InvalidPeriod, RoomTaken, Service, Store, UnknownBooking, UnknownRoom
from bookings.reports import occupied_hours, owed

NOW = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)


def at(hour: int, minute: int = 0, day: int = 3) -> datetime:
    """A time in March 2026, UTC."""
    return datetime(2026, 3, day, hour, minute, tzinfo=timezone.utc)


class BookingTests(unittest.TestCase):
    """Criteria AC-1 to AC-6."""

    def setUp(self) -> None:
        self.store = Store()
        self.service = Service(self.store, lambda: NOW)
        self.service.add_room("Oak", 1000)

    def test_ac_1_books_and_prices(self) -> None:
        self.assertEqual(self.service.book("Oak", "ana", at(9), at(10, 30)), 1)
        self.assertEqual(self.service.get(1)["price"], 1500)
        self.assertEqual(self.service.book("Oak", "ben", at(10, 30), at(11)), 2)

    def test_ac_2_refuses_an_occupied_room_and_changes_nothing(self) -> None:
        self.service.book("Oak", "ana", at(9), at(11))
        with self.assertRaises(RoomTaken):
            self.service.book("Oak", "ben", at(10), at(12))
        self.assertEqual((len(self.store.data["bookings"]), len(self.store.data["journal"])), (1, 1))

    def test_ac_3_refuses_a_bad_period_or_room(self) -> None:
        for start, end in ((at(9), at(9)), (at(9), at(8)), (NOW - timedelta(minutes=1), at(9)),
                           (datetime(2026, 3, 3, 9), datetime(2026, 3, 3, 10))):
            with self.assertRaises(InvalidPeriod):
                self.service.book("Oak", "ana", start, end)
        with self.assertRaises(UnknownRoom):
            self.service.book("Elm", "ana", at(9), at(10))
        with self.assertRaises(UnknownBooking):
            self.service.get(1)

    def test_ac_4_lists_a_day_in_the_zone_of_the_room(self) -> None:
        self.service.add_room("Fir", 1000, "America/New_York")
        self.service.book("Fir", "ana", at(3, day=4), at(4, day=4))
        self.assertEqual(self.service.day("Fir", date(2026, 3, 3)), [1])
        self.assertEqual(self.service.day("Fir", date(2026, 3, 4)), [])
        with self.assertRaises(UnknownRoom):
            self.service.day("Elm", date(2026, 3, 3))

    def test_ac_5_figures(self) -> None:
        self.service.book("Oak", "ana", at(9), at(11))
        self.service.book("Oak", "ben", at(11), at(12))
        self.assertEqual(occupied_hours(self.store, "Oak", at(10), at(18)), 2.0)
        self.assertEqual(owed(self.store, "ana"), 2000)

    def test_ac_6_keeps_the_data_in_a_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            service = Service(Store(path), lambda: NOW)
            service.add_room("Oak", 1000)
            service.book("Oak", "ana", at(9), at(10))
            self.assertEqual(Service(Store(path)).get(1)["member"], "ana")
            self.assertEqual(json.loads(path.read_text())["journal"][0]["event"], "booked")


if __name__ == "__main__":
    unittest.main()
