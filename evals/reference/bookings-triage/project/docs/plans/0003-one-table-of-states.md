# Plan 0003: One table of states

Status: done on 2026-03-03
Work: preparation of the monthly statement
Criteria: AC-5
Size: 2 tasks, about 20 changed lines outside tests

## Approach

Every booking carries its state, `booked` included, and what a member owes is
read from one table of states instead of a chain of exceptions.

## Interfaces

None changes.

## Reuses

`Store.change()`, `states`.

## Files

`bookings/service.py`, `bookings/reports.py`.

## Tasks

- [x] 1. Write the state `booked` on each booking made or confirmed (AC-1, AC-10). Done when: `python tools/check.py`
- [x] 2. Read what is owed from the table of states (AC-5). Done when: `python tools/check.py`

## Needs agreement

Nothing.

## Out of scope

The statement itself.

## Progress

- 2026-03-02 14:00 task 1 started
- 2026-03-02 15:10 task 1 verified
- 2026-03-03 09:00 task 2 started
- 2026-03-03 09:40 task 2 verified
