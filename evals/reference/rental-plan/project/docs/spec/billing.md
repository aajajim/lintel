# Spec area: Billing

Prefix: `BIL`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

Rates, invoices and payments.

## Acceptance criteria

- AC-BIL-1: WHEN an order is priced THE SYSTEM SHALL apply the rate for its length and the discount of the contract (BR-9, BR-11)
- AC-BIL-2: WHEN days are counted THE SYSTEM SHALL count Saturdays half and Sundays and holidays not, unless the machine was used (BR-10)
- AC-BIL-3: WHEN a month ends THE SYSTEM SHALL issue one invoice per site on its last working day (BR-29)
- AC-BIL-4: WHEN an invoice is issued THE SYSTEM SHALL give it the next number, keep its PDF and send it
- AC-BIL-5: WHEN an invoice is wrong THE SYSTEM SHALL let accounting issue a credit note and a new invoice
- AC-BIL-6: WHEN fuel is charged THE SYSTEM SHALL use the price of the day of return (BR-14)
- AC-BIL-7: WHEN a payment arrives at the bank THE SYSTEM SHALL match it to its invoice
- AC-BIL-8: WHEN a payment matches no invoice THE SYSTEM SHALL list it for accounting
- AC-BIL-9: WHEN an invoice is late THE SYSTEM SHALL send reminders after 5, 20 and 40 days (BR-32)
- AC-BIL-10: WHEN an invoice is disputed THE SYSTEM SHALL stop its reminders (BR-31)
- AC-BIL-11: WHEN a deposit is due back THE SYSTEM SHALL return it to the account it came from
- AC-BIL-12: WHEN rates change THE SYSTEM SHALL use the new ones for orders made from that day on
