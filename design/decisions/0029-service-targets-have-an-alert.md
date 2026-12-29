# 0029: Each service target of the spec has an alert

Date: 2026-12-29
Status: accepted

## Context

Production could fail its users without Lintel knowing what was promised. The
spec asked for "response times, availability" in one line, and nothing
compared them with a running service.

## Decision

- The spec has a table of service targets, `ST-1` onward, never renumbered.
- The rule that raises an alert names the target's identifier, and the target
  names the rule's file. `spec_check.py` compares the two, as it does for
  criteria and tests.
- The Python starter uses Prometheus, on the same machine, with one rule per
  target and a test for each. The application counts its requests and offers
  the figures on a port that is not published.
- The rehearsal in CI stops the service and waits for the alert.

## Alternatives considered

- A script of our own instead of Prometheus: less to run, but every project
  would maintain a small monitor, and leave it for a real one later.
- Alerting on how fast the yearly allowance of errors is used up: the better
  practice at volume. A new service has too few requests for it.
- A hosted monitor: an account and a price that belong to one vendor.

## Consequences

- One more container on the machine, about 100 MB of memory.
- The check compares identifiers. Whether the rule measures what the target
  says is for its test and the reviewer.
- `not yet` passes the check, so that a spec can be approved before the
  skeleton; the skeleton's exit check does not accept it.
