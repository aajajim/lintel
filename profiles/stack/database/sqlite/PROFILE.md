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

| Check                       | Tool                         | Required from | Needs network |
|-----------------------------|------------------------------|---------------|---------------|
| Migrations apply from empty | CI job on a fresh file       | standard      | no |
| Models match migrations     | drift check in CI            | standard      | no |
| Foreign keys enforced       | test that a bad insert fails | standard      | no |

## At skeleton

One migration that creates two tables linked by a foreign key, and the test
proving that an insert breaking the key fails. One table is not enough: a
foreign key cannot be tested without a second one.
