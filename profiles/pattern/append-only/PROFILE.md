# Pattern: append-only tables

## Do not use when

Rows legitimately need to change and no one needs proof they did not.

## Conventions

- The application's database account has insert and select rights on these
  tables, and no update or delete right. The rule is a permission, not a
  convention.
- A correction is a new row that refers to the one it corrects.
- Each row records who or what wrote it and when.
- Current state is derived, in a view or a separately rebuilt table, never
  by editing history.
- Retention and legally required erasure are designed at the spec stage,
  since rows cannot simply be deleted: record the approach as a decision.
- Where tampering must be detectable, each row carries a hash that includes
  the previous row's hash.

## Checks

| Check                                   | Enforced by                 |
|-----------------------------------------|-----------------------------|
| Update and delete are refused           | test using the app account  |
| Derived state rebuilds from history     | test                        |
| Hash chain intact, where used           | verification job            |

## At spec

List each append-only table's entity in the spec's `Data patterns` table,
with who needs the proof and how long rows are kept. State how a mistake is
corrected and how a legally required erasure is handled.

## At review

Check for migrations that grant update or delete, and for state stored
only in a derived table.

## When adopted

For each table becoming append-only, plan the removal of the update and
delete rights and the rewrite of every code path that modified rows.
Existing rows keep whatever history they had; the proof starts at the
adoption date.
