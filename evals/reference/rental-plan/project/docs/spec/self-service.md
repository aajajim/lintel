# Spec area: Self-service

Prefix: `SELF`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

What the users of a company do on their own, on the web, without the desk.

## Acceptance criteria

- AC-SELF-1: WHEN a user opens the start page THE SYSTEM SHALL list the rentals and orders of their sites, the next to end first
- AC-SELF-2: WHEN someone registers a company we do not know THE SYSTEM SHALL create it with them as administrator and let them order at once
- AC-SELF-3: WHEN a user looks at a model THE SYSTEM SHALL show how many are free at each depot on the days they chose
- AC-SELF-4: WHEN a site manager extends a rental THE SYSTEM SHALL accept any later day on which the machine is not reserved for another order, at once and without the desk
- AC-SELF-5: WHEN a rental is extended THE SYSTEM SHALL price the added days at the rates in force on the day of the extension
- AC-SELF-6: WHEN a site manager confirms an extension THE SYSTEM SHALL show what the added days cost
- AC-SELF-7: WHEN a user cancels a delivery THE SYSTEM SHALL cancel it free of charge until the truck leaves
- AC-SELF-8: WHEN a user returns a machine to a depot themselves and declares it undamaged THE SYSTEM SHALL make it available for the next order straight away
- AC-SELF-9: WHEN a machine will be delivered THE SYSTEM SHALL send a text message with the name of the driver two hours before the window opens; the first window is at 07:00
- AC-SELF-10: WHEN `accounts` corrects the company's invoice address THE SYSTEM SHALL show the new address on all its invoices, those of the past included
- AC-SELF-11: WHEN `accounts` pays an invoice by card THE SYSTEM SHALL keep the card for the next time, so that it need not be typed again
- AC-SELF-12: WHEN a user asks to be forgotten THE SYSTEM SHALL erase their name wherever it is kept, delivery notes included
- AC-SELF-13: WHEN a rental has lasted longer than 28 days THE SYSTEM SHALL let it be extended like any other
- AC-SELF-14: WHEN a user chooses a language THE SYSTEM SHALL show the site in it from then on, and write to them in it
