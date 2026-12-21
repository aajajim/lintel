# Reporting: Power BI

## Conventions

- Reports never read the application's tables. They read a reporting layer
  (views or tables in a dedicated schema) that is part of the codebase,
  created by migrations and covered by tests.
- The reporting layer is a contract. Changing or removing a column is a
  breaking change and goes through the `amend` or change workflow.
- Reporting uses its own read-only database account, limited to the
  reporting schema.
- Report and semantic-model definitions are kept in version control in the
  text project format, not as binary files, and move from development to
  test to production through a deployment pipeline. Check the release
  status of the project format for the version in use.
- Measures are defined once, in the semantic model, with a description.
  A figure that also exists in the application is computed the same way and
  the two are reconciled by a test.
- Access to rows in reports follows the same rules as in the application,
  through row-level security in the semantic model.

## Structure

```
reporting/
  layer/          definition of the reporting views, with their tests
  powerbi/        report and semantic-model project files
  README.md       each dataset: source views, refresh, owner
```

## Checks

| Check                                 | Tool                                   | Required from | Needs network |
|---------------------------------------|----------------------------------------|---------------|---------------|
| Reporting views build and return the expected shape | database tests           | standard      | no |
| Contract unchanged unless declared    | test comparing views to a stored schema | standard     | no |
| Figures reconcile with the application | reconciliation tests on sample data   | standard      | no |
| Model best-practice rules             | best-practice analyser on the project files in CI | regulated | no |
| Row-level security                    | tests per role on the reporting layer  | regulated     | no |
| Every measure documented              | check on the model definition          | regulated     | no |

## At spec

For each report: who reads it, the figures it shows with their definition,
how fresh the data must be, and who may see which rows.

## At skeleton

The reporting schema, one view, its contract test, and the read-only
account.

## At review

Check for reports reading application tables, measures duplicated with
different logic, and contract changes not declared as such.
