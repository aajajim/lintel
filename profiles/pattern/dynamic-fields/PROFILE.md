# Pattern: catalogue-driven dynamic fields

## Do not use when

The fields are known and stable. Real columns are simpler, faster and
safer; use this only for fields that administrators must define at run
time.

## Conventions

- A catalogue defines each dynamic field: entity, key, label, data type,
  whether required, validation rule, allowed values, order, and whether it
  is active. The catalogue is data, managed through the application.
- Core fields stay real columns. Dynamic values are stored separately, in a
  structured document column or a values table; record the choice as a
  decision.
- Every write is validated against the catalogue in the back end.
- Changing a field's type, or deleting a field that has values, is not
  allowed. Fields are retired, not removed.
- Catalogue changes are versioned and audited: who changed what, when.
- The front end renders forms and lists from the catalogue, through the
  same shared components as fixed fields.
- Reporting receives dynamic fields through a defined projection, so
  reports do not parse the raw storage.
- Field keys are stable identifiers, separate from labels, and never reused.

## Checks

| Check                                           | Enforced by |
|-------------------------------------------------|-------------|
| A value violating the catalogue is rejected     | API tests per data type |
| Type change or deletion with values is refused  | test        |
| A new field appears in forms without a release  | end-to-end test |
| Catalogue changes are recorded                  | test        |
| Queries on dynamic fields meet the time budget  | timed test, with indexes |

## At spec

List each entity that accepts dynamic fields in the spec's `Data patterns`
table, with who may define the fields and the data types allowed. Entities
not listed have fixed fields only.

## At review

Check for business logic that depends on a specific dynamic field's key:
such a field should be a real column.

## When adopted

Decide which existing columns, if any, become dynamic fields; most should
stay real columns. Plan the catalogue's first content and who administers
it.
