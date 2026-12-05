# Database: SQLite

## Conventions

- Every schema change is a migration in version control.
- Turn foreign-key enforcement on for every connection; it is off by
  default.
- Use strict tables where the installed version supports them, since
  column types are otherwise not enforced.
- One writer at a time. If the spec needs concurrent writers, record a
  decision to move to a server database before building further.
- The database file is never committed. Back it up by copying it through
  the engine's backup command, not by copying an open file.

## Checks

| Check                       | Tool                         | Required from |
|-----------------------------|------------------------------|---------------|
| Migrations apply from empty | CI job on a fresh file       | standard      |
| Models match migrations     | drift check in CI            | standard      |
| Foreign keys enforced       | test that a bad insert fails | standard      |

## At skeleton

One migration that creates one table, and the test proving foreign keys are
enforced.
