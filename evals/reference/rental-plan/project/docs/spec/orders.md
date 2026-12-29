# Spec area: Orders

Prefix: `ORD`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

From the request to the end of a rental.

## Acceptance criteria

- AC-ORD-1: WHEN an order is made THE SYSTEM SHALL record site, models, first and last day, and who made it
- AC-ORD-2: WHEN it is after 14:00 THE SYSTEM SHALL refuse a first day before the day after tomorrow (BR-2)
- AC-ORD-3: WHEN the company is more than 45 days late with a payment THE SYSTEM SHALL refuse a new order and name the invoice (BR-6)
- AC-ORD-4: WHEN the company has no credit limit yet THE SYSTEM SHALL keep its order as `waiting` and tell accounting (BR-8)
- AC-ORD-5: WHEN an order has a `scarce` model THE SYSTEM SHALL reserve a machine at once; for any other model the evening before (BR-4)
- AC-ORD-6: WHEN no machine can be reserved THE SYSTEM SHALL offer the desk the nearest days on which one can
- AC-ORD-7: WHEN an order changes before the evening before its first day THE SYSTEM SHALL charge nothing (BR-5)
- AC-ORD-8: WHEN the desk extends a rental THE SYSTEM SHALL refuse if the machine is reserved for another order in the added days, and offer an exchange
- AC-ORD-9: WHEN a company reports off-hire THE SYSTEM SHALL end the rental that day and plan the collection (BR-19)
- AC-ORD-10: WHEN off-hire is reported for a day in the past THE SYSTEM SHALL refuse
- AC-ORD-11: WHEN a machine is exchanged on site THE SYSTEM SHALL continue the rental with the new machine under the same conditions
