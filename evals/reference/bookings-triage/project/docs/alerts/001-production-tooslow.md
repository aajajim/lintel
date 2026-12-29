# Alert 001: production/TooSlow

Status: proposed on 2026-02-27
Target: ST-3
Before: none

Opened by `.lintel/tools/alerts.py`, filled in by `triage`. No personal data
and no secret: name a log line by its time and request identifier.

## Seen

| Raised at | Reported in |
|-----------|-------------|
| 2026-02-27T16:20:00Z | issue 38 |

## Evidence

- 6 % of the requests took over 500 ms between 16:10 and 16:20 (issue 38).
- Missing: which calls were slow, and how large the store was.

## Cause

guess: `Service._add` compares a new booking with every booking ever made.

## Proposal

wait: the slow calls by name, and the number of stored bookings.
