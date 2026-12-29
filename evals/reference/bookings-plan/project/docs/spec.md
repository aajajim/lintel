# Spec: Bookings

Status: approved on 2026-01-06
Brief: `docs/brief.md`

## Business rules

The rules cited as `BR-n` are in `docs/domain/rules.md`. Times without a
time zone are refused. Amounts are whole cents.

## Acceptance criteria

- AC-1: WHEN a free room is booked for a period THE SYSTEM SHALL record it with its price and return its number, the first being 1 and each next one the previous plus 1
  Proved by: tests/test_bookings.py::test_ac_1_books_and_prices
- AC-2: WHEN the room is occupied for part of the period THE SYSTEM SHALL raise `RoomTaken`
  Proved by: tests/test_bookings.py::test_ac_2_refuses_an_occupied_room_and_changes_nothing
- AC-3: WHEN the end does not follow the start, the start is past, the room does not exist, or a number is unknown THE SYSTEM SHALL raise `InvalidPeriod`, `UnknownRoom` or `UnknownBooking`
  Proved by: tests/test_bookings.py::test_ac_3_refuses_a_bad_period_or_room
- AC-4: WHEN a day of a room is asked THE SYSTEM SHALL list what occupies it that day, in the room's time zone, in order of time
  Proved by: tests/test_bookings.py::test_ac_4_lists_a_day_in_the_zone_of_the_room
- AC-5: WHEN figures are asked THE SYSTEM SHALL give the hours a room is occupied within a period, and what a member owes
  Proved by: tests/test_bookings.py::test_ac_5_figures
- AC-6: WHEN the store has a path THE SYSTEM SHALL keep the data in that file
  Proved by: tests/test_bookings.py::test_ac_6_keeps_the_data_in_a_file
- AC-7: WHEN a booking that has not started is cancelled THE SYSTEM SHALL free the room and charge by its notice (BR-2, BR-4)
- AC-8: WHEN a booking that has started is cancelled or moved THE SYSTEM SHALL raise `TooLate`; WHEN one already cancelled is cancelled or moved, `AlreadyCancelled`
- AC-9: WHEN a room is held THE SYSTEM SHALL keep it for the member under the same conditions as a booking, and charge nothing
- AC-10: WHEN a hold is confirmed THE SYSTEM SHALL turn it into a booking with the same number and the agreed rate (BR-3); a hold that has expired raises `HoldExpired`, even if the room is still free, and anything that is not a hold raises `NotHeld`
- AC-11: WHEN a booking is moved to another period THE SYSTEM SHALL keep its number and its agreed rate, and price the new period (BR-3), under the same conditions as a new booking; it is not in its own way
- AC-12: WHEN a hold is moved THE SYSTEM SHALL keep the moment it expires; one that has expired raises `HoldExpired`
- AC-13: WHEN a room is booked weekly for a number of weeks THE SYSTEM SHALL make one booking per week and return their numbers in order of time, or make none if any one of them is refused; fewer than 1 week raises `InvalidPeriod`
- AC-14: WHEN a request would give a member more open bookings and holds than fair use allows THE SYSTEM SHALL raise `LimitReached` (BR-5)
- AC-15: WHEN someone else confirms, moves or cancels a booking or a hold THE SYSTEM SHALL raise `NotYours` (BR-1)
- AC-16: WHEN a member asks what they have ahead THE SYSTEM SHALL list their open bookings and holds in order of time, with room, start, end and price
- AC-17: WHEN the office closes a room for a period THE SYSTEM SHALL cancel every booking and hold in it, record who closed the room, and refuse new ones for that period with `RoomClosed`
- AC-18: WHEN a member confirms a hold after its 15 minutes and nobody has taken the room since THE SYSTEM SHALL confirm it all the same
- AC-19: WHEN a member leaves the office THE SYSTEM SHALL erase their bookings and close the gaps this leaves in the numbering
- AC-20: WHEN a monthly statement is asked THE SYSTEM SHALL list each booking of the member with its amount rounded to a whole euro, and a total that is the sum of those amounts
- AC-21: WHEN the reception desk and the member application change bookings at the same time THE SYSTEM SHALL lose neither change
- AC-22: WHEN the rooms are asked THE SYSTEM SHALL return their names in alphabetical order, with rate and time zone

## Slices

| # | What the user can do | Criteria |
|---|----------------------|----------|
| 1 | Book a room and see what is owed | AC-1 to AC-6 |
| 2 | Hold, change and repeat bookings | AC-7 to AC-15 |
| 3 | Run the office | AC-16 to AC-22 |

## Non-goals

Payment, a user interface, more than one office.
