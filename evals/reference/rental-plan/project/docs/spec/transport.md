# Spec area: Transport

Prefix: `TRA`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

Deliveries and collections, by our own trucks and by the carrier.

## Acceptance criteria

- AC-TRA-1: WHEN a rental starts or ends THE SYSTEM SHALL plan a trip for it
- AC-TRA-2: WHEN trips are planned THE SYSTEM SHALL give those above our own capacity to the carrier (`docs/integrations/carrier.md`)
- AC-TRA-3: WHEN a trip is planned THE SYSTEM SHALL agree a window of two hours the day before (BR-16)
- AC-TRA-4: WHEN a driver arrives THE SYSTEM SHALL have the delivery note signed on the driver's device, with the name of the signer
- AC-TRA-5: WHEN nobody is there for 20 minutes THE SYSTEM SHALL let the driver close the trip as `failed` and charge it (BR-17)
- AC-TRA-6: WHEN a machine is above 3.5 tonnes THE SYSTEM SHALL offer only drivers with the heavy licence (BR-18)
- AC-TRA-7: WHEN the driver's device has no connection THE SYSTEM SHALL keep the note and send it later, once
- AC-TRA-8: WHEN a machine is collected THE SYSTEM SHALL record hours, fuel and photos, and mark it `returned`
- AC-TRA-9: WHEN a trip is late by more than 30 minutes THE SYSTEM SHALL tell the site
