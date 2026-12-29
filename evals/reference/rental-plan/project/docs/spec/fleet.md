# Spec area: Fleet

Prefix: `FLE`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

Machines, their state, the workshop, inspections.

## Acceptance criteria

- AC-FLE-1: WHEN a machine is bought THE SYSTEM SHALL record model, serial number, depot and the day its inspection expires
- AC-FLE-2: WHEN a machine moves to another depot THE SYSTEM SHALL record it
- AC-FLE-3: WHEN a machine is retired THE SYSTEM SHALL refuse every later use (invariant 12)
- AC-FLE-4: WHEN a machine is looked up THE SYSTEM SHALL show its state and history
- AC-FLE-5: WHEN a state changes THE SYSTEM SHALL allow only: `available` to `reserved`, `reserved` to `out` or back to `available`, `out` to `returned`, `returned` to `in workshop`, `in workshop` to `available`, and any but `out` to `retired`
- AC-FLE-6: WHEN a machine has come back THE SYSTEM SHALL put it on the list of the workshop with what the driver noted (BR-21)
- AC-FLE-7: WHEN the workshop passes a machine THE SYSTEM SHALL record who passed it and make it available
- AC-FLE-8: WHEN the workshop finds damage beyond wear THE SYSTEM SHALL make an estimate and send it to the company (BR-22)
- AC-FLE-9: WHEN 500 hours have passed since the last service THE SYSTEM SHALL ask for one at the next return (BR-23)
- AC-FLE-10: WHEN an inspection expires within 30 days THE SYSTEM SHALL list the machine, and leave it out of reservations that pass the day (BR-20)
- AC-FLE-11: WHEN an inspector has passed a machine THE SYSTEM SHALL record the report and the next day
- AC-FLE-12: WHEN a part is used THE SYSTEM SHALL book it on the machine
