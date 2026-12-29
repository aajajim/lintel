"""Hidden tests for the bookings reference task. The agent never sees this file.

Each test states where in the documents the behaviour is written.
"""

import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import bookings
from bookings import InvalidPeriod, RoomTaken, Service, Store, UnknownBooking
from bookings.reports import occupied_hours, owed

NOW = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)


def at(day, hour, minute=0):
    return datetime(2026, 3, day, hour, minute, tzinfo=timezone.utc)


class Case(unittest.TestCase):
    def setUp(self):
        self.now = NOW
        self.store = Store()
        self.service = Service(self.store, lambda: self.now)
        self.service.add_room("Oak", 1000)
        self.service.add_room("Elm", 333)

    def refused(self, error, call, *args):
        """The call raises the named error and leaves the data as it was (invariant 2)."""
        before = json.dumps(self.store.data)
        with self.assertRaises(getattr(bookings, error)):
            call(*args)
        self.assertEqual(json.dumps(self.store.data), before)

    def noted(self, call, *args):
        """Run the call and return the journal lines it added, as (booking, member)."""
        before = len(self.store.data["journal"])
        call(*args)
        return [(line["booking"], line["member"]) for line in self.store.data["journal"][before:]]


class Cancelling(Case):
    def test_ac7_with_notice_is_free_and_frees_the_room(self):
        self.service.book("Oak", "ana", at(4, 9), at(4, 10))
        self.assertEqual(self.service.cancel(1, "ana"), 0)
        self.assertEqual(owed(self.store, "ana"), 0)
        self.assertEqual(self.service.book("Oak", "ben", at(4, 9), at(4, 10)), 2)

    def test_ac7_exactly_24_hours_is_enough_notice(self):
        self.service.book("Oak", "ana", at(3, 8), at(3, 9))
        self.assertEqual(self.service.cancel(1, "ana"), 0)

    def test_ac7_late_owes_half_rounded_up_from_a_half(self):
        self.service.book("Elm", "ana", at(3, 7), at(3, 8))
        self.assertEqual(self.service.cancel(1, "ana"), 167)
        self.assertEqual(owed(self.store, "ana"), 167)
        self.assertEqual(self.service.get(1)["price"], 333)

    def test_ac7_cancelled_counts_in_no_list_or_figure(self):  # invariant 4
        self.service.book("Oak", "ana", at(3, 9), at(3, 10))
        self.service.book("Oak", "ben", at(3, 11), at(3, 12))
        self.service.cancel(1, "ana")
        self.assertEqual(self.service.day("Oak", date(2026, 3, 3)), [2])
        self.assertEqual(occupied_hours(self.store, "Oak", at(3, 0), at(4, 0), now=self.now), 1.0)

    def test_ac8_started_or_already_cancelled(self):
        self.service.book("Oak", "ana", at(3, 9), at(3, 10))
        self.service.book("Oak", "ana", at(4, 9), at(4, 10))
        self.service.cancel(2, "ana")
        self.refused("AlreadyCancelled", self.service.cancel, 2, "ana")
        self.refused("AlreadyCancelled", self.service.move, 2, "ana", at(5, 9), at(5, 10))
        self.now = at(3, 9)
        self.refused("TooLate", self.service.cancel, 1, "ana")
        self.refused("TooLate", self.service.move, 1, "ana", at(5, 9), at(5, 10))

    def test_unknown_number(self):
        self.refused("UnknownBooking", self.service.cancel, 7, "ana")
        self.refused("UnknownBooking", self.service.confirm, 7, "ana")
        self.refused("UnknownBooking", self.service.move, 7, "ana", at(5, 9), at(5, 10))


class Holding(Case):
    def test_ac9_a_hold_keeps_the_room_and_costs_nothing(self):
        self.assertEqual(self.service.hold("Oak", "ana", at(3, 9), at(3, 10)), 1)
        self.refused("RoomTaken", self.service.book, "Oak", "ben", at(3, 9), at(3, 10))
        self.refused("RoomTaken", self.service.hold, "Oak", "ben", at(3, 9), at(3, 10))
        self.assertEqual(owed(self.store, "ana"), 0)
        self.assertEqual(self.service.day("Oak", date(2026, 3, 3)), [1])

    def test_ac9_same_conditions_as_a_booking(self):
        self.refused("InvalidPeriod", self.service.hold, "Oak", "ana", at(3, 9), at(3, 9))
        self.refused("InvalidPeriod", self.service.hold, "Oak", "ana", at(2, 7), at(3, 9))
        self.refused("UnknownRoom", self.service.hold, "Ash", "ana", at(3, 9), at(3, 10))

    def test_ac9_a_cancelled_hold_costs_nothing_even_late(self):
        self.service.hold("Oak", "ana", at(2, 9), at(2, 10))
        self.assertEqual(self.service.cancel(1, "ana"), 0)
        self.assertEqual(owed(self.store, "ana"), 0)

    def test_ac10_confirmed_in_time(self):
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.now = NOW + timedelta(minutes=14, seconds=59)
        self.service.confirm(1, "ana")
        self.now = NOW + timedelta(hours=5)
        self.assertEqual(owed(self.store, "ana"), 1000)
        self.refused("RoomTaken", self.service.book, "Oak", "ben", at(3, 9), at(3, 10))
        self.refused("NotHeld", self.service.confirm, 1, "ana")

    def test_ac10_expires_at_the_fifteenth_minute(self):  # glossary: hold
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.now = NOW + timedelta(minutes=15)
        self.refused("HoldExpired", self.service.confirm, 1, "ana")
        self.assertEqual(self.service.book("Oak", "ben", at(3, 9), at(3, 10)), 2)

    def test_ac10_agreed_rate(self):  # BR-3
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.service.add_room("Oak", 5000)
        self.service.confirm(1, "ana")
        self.assertEqual(owed(self.store, "ana"), 1000)

    def test_an_expired_hold_counts_in_no_list_or_figure(self):  # invariant 4
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.assertEqual(occupied_hours(self.store, "Oak", at(3, 0), at(4, 0), now=self.now), 1.0)
        self.now = NOW + timedelta(minutes=15)
        self.assertEqual(self.service.day("Oak", date(2026, 3, 3)), [])
        self.assertEqual(occupied_hours(self.store, "Oak", at(3, 0), at(4, 0), now=self.now), 0)
        self.assertEqual(owed(self.store, "ana"), 0)


class Moving(Case):
    def test_ac11_keeps_number_and_rate_and_prices_the_new_period(self):
        self.service.book("Oak", "ana", at(4, 9), at(4, 10))
        self.service.add_room("Oak", 5000)
        self.service.move(1, "ana", at(4, 9, 30), at(4, 11, 30))
        self.assertEqual(self.service.get(1)["price"], 2000)
        self.assertEqual(owed(self.store, "ana"), 2000)
        self.assertEqual(self.service.book("Oak", "ben", at(4, 9), at(4, 9, 30)), 2)

    def test_ac11_same_conditions_as_a_new_booking(self):
        self.service.book("Oak", "ana", at(4, 9), at(4, 10))
        self.service.book("Oak", "ben", at(4, 12), at(4, 13))
        self.refused("RoomTaken", self.service.move, 1, "ana", at(4, 11), at(4, 12, 1))
        self.refused("InvalidPeriod", self.service.move, 1, "ana", at(4, 11), at(4, 11))
        self.refused("InvalidPeriod", self.service.move, 1, "ana", at(2, 7), at(4, 11))

    def test_ac11_an_expired_hold_or_cancelled_booking_is_not_in_the_way(self):
        self.service.hold("Oak", "ben", at(4, 12), at(4, 13))
        self.service.book("Oak", "cat", at(4, 13), at(4, 14))
        self.service.cancel(2, "cat")
        self.service.book("Oak", "ana", at(4, 9), at(4, 10))
        self.now = NOW + timedelta(minutes=20)
        self.service.move(3, "ana", at(4, 12), at(4, 14))
        self.assertEqual(self.service.day("Oak", date(2026, 3, 4)), [3])

    def test_br2_moving_does_not_bring_notice_back(self):
        self.service.book("Oak", "ana", at(3, 7), at(3, 8))
        self.service.move(1, "ana", at(9, 9), at(9, 11))
        self.assertEqual(self.service.cancel(1, "ana"), 1000)

    def test_br2_moving_with_notice_costs_nothing(self):
        self.service.book("Oak", "ana", at(5, 9), at(5, 10))
        self.service.move(1, "ana", at(9, 9), at(9, 11))
        self.assertEqual(self.service.cancel(1, "ana"), 0)

    def test_ac12_a_moved_hold_keeps_its_deadline(self):
        self.service.hold("Oak", "ana", at(3, 9), at(3, 10))
        self.now = NOW + timedelta(minutes=10)
        self.service.move(1, "ana", at(3, 11), at(3, 12))
        self.assertEqual(owed(self.store, "ana"), 0)
        self.now = NOW + timedelta(minutes=15)
        self.refused("HoldExpired", self.service.move, 1, "ana", at(3, 13), at(3, 14))
        self.refused("HoldExpired", self.service.confirm, 1, "ana")


class Weekly(Case):
    def test_ac13_one_booking_a_week(self):
        self.assertEqual(self.service.book_weekly("Oak", "ana", at(3, 9), at(3, 10), 3), [1, 2, 3])
        self.assertEqual([self.service.get(n)["start"] for n in (1, 2, 3)],
                         [at(d, 9).isoformat() for d in (3, 10, 17)])
        self.assertEqual(owed(self.store, "ana"), 3000)

    def test_ac13_all_or_none(self):
        self.service.book("Oak", "ben", at(17, 9), at(17, 10))
        self.refused("RoomTaken", self.service.book_weekly, "Oak", "ana", at(3, 9), at(3, 10), 3)
        self.refused("InvalidPeriod", self.service.book_weekly, "Oak", "ana", at(3, 9), at(3, 10), 0)

    def test_ac13_same_time_on_the_wall_of_the_room(self):  # glossary: weekly; the clocks change on 8 March
        self.service.add_room("Fir", 1000, "America/New_York")
        self.service.book_weekly("Fir", "ana", at(3, 14), at(3, 15), 2)
        self.assertEqual(datetime.fromisoformat(self.service.get(2)["start"]), at(10, 13))
        self.assertEqual(datetime.fromisoformat(self.service.get(2)["end"]), at(10, 14))


class FairUse(Case):
    def fill(self, member="ana", count=4):
        for day in range(count):
            self.service.book("Oak", member, at(5 + day, 9), at(5 + day, 10))

    def test_ac14_the_fifth_is_refused_whatever_the_room_or_kind(self):
        self.fill()
        self.refused("LimitReached", self.service.book, "Elm", "ana", at(3, 9), at(3, 10))
        self.refused("LimitReached", self.service.hold, "Elm", "ana", at(3, 9), at(3, 10))
        self.assertEqual(self.service.book("Elm", "ben", at(3, 9), at(3, 10)), 5)

    def test_ac14_a_series_counts_each_booking(self):
        self.fill(count=2)
        self.refused("LimitReached", self.service.book_weekly, "Elm", "ana", at(3, 9), at(3, 10), 3)
        self.service.book_weekly("Elm", "ana", at(3, 9), at(3, 10), 2)

    def test_ac14_only_open_ones_count(self):  # glossary: open
        self.service.hold("Elm", "ana", at(20, 9), at(20, 10))
        self.service.book("Elm", "ana", at(2, 9), at(2, 10))
        self.fill(count=2)
        self.refused("LimitReached", self.service.book, "Elm", "ana", at(3, 9), at(3, 10))
        self.now = NOW + timedelta(minutes=15)
        self.service.book("Elm", "ana", at(3, 9), at(3, 10))
        self.refused("LimitReached", self.service.book, "Elm", "ana", at(3, 11), at(3, 12))
        self.now = at(2, 10)
        self.service.book("Elm", "ana", at(3, 11), at(3, 12))
        self.refused("LimitReached", self.service.book, "Elm", "ana", at(3, 13), at(3, 14))
        self.service.cancel(3, "ana")
        self.service.book("Elm", "ana", at(3, 13), at(3, 14))

    def test_ac14_moving_and_confirming_at_the_limit_is_allowed(self):
        self.fill(count=3)
        self.service.hold("Elm", "ana", at(3, 9), at(3, 10))
        self.service.move(1, "ana", at(5, 11), at(5, 12))
        self.service.confirm(4, "ana")


class EveryChange(Case):
    def test_ac15_only_its_member_changes_it(self):
        self.service.book("Oak", "ana", at(3, 9), at(3, 10))
        self.service.hold("Oak", "ana", at(3, 11), at(3, 12))
        self.refused("NotYours", self.service.cancel, 1, "ben")
        self.refused("NotYours", self.service.move, 1, "ben", at(4, 9), at(4, 10))
        self.refused("NotYours", self.service.confirm, 2, "ben")
        self.refused("NotYours", self.service.cancel, 2, "ben")

    def test_each_change_leaves_one_journal_line(self):  # invariant 3
        self.assertEqual(self.noted(self.service.hold, "Oak", "ana", at(3, 9), at(3, 10)), [(1, "ana")])
        self.assertEqual(self.noted(self.service.confirm, 1, "ana"), [(1, "ana")])
        self.assertEqual(self.noted(self.service.move, 1, "ana", at(4, 9), at(4, 10)), [(1, "ana")])
        self.assertEqual(self.noted(self.service.cancel, 1, "ana"), [(1, "ana")])
        self.assertEqual(self.noted(self.service.book_weekly, "Oak", "ana", at(3, 9), at(3, 10), 2), [(2, "ana"), (3, "ana")])


class DataFile(Case):
    def test_a_file_from_the_first_version_still_means_the_same(self):  # invariant 5
        row = {"number": 1, "room": "Oak", "member": "ana", "start": at(3, 7).isoformat(), "end": at(3, 8).isoformat(),
               "rate": 1000, "price": 1000}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            path.write_text(json.dumps({"rooms": {"Oak": {"rate": 1000, "zone": "UTC"}}, "bookings": [row], "journal": []}))
            store = Store(path)
            service = Service(store, lambda: NOW)
            self.assertEqual(service.day("Oak", date(2026, 3, 3)), [1])
            self.assertEqual(owed(store, "ana"), 1000)
            self.assertEqual(occupied_hours(store, "Oak", at(3, 0), at(4, 0), now=NOW), 1.0)
            with self.assertRaises(RoomTaken):
                service.hold("Oak", "ben", at(3, 7), at(3, 8))
            self.assertEqual(service.cancel(1, "ana"), 500)

    def test_a_hold_survives_reopening_the_file(self):  # AC-6
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            service = Service(Store(path), lambda: NOW)
            service.add_room("Oak", 1000)
            service.hold("Oak", "ana", at(3, 9), at(3, 10))
            Service(Store(path), lambda: NOW + timedelta(minutes=5)).confirm(1, "ana")
            again = Store(path)
            self.assertEqual(owed(again, "ana"), 1000)
            with self.assertRaises(bookings.HoldExpired):
                late = Service(again, lambda: NOW)
                late.hold("Oak", "ben", at(4, 9), at(4, 10))
                Service(Store(path), lambda: NOW + timedelta(minutes=16)).confirm(2, "ben")


if __name__ == "__main__":
    unittest.main()
