# Database: PostgreSQL

## Conventions

- Every schema change is a migration in version control, applied by the
  pipeline, never by hand.
- Each migration has a reverse, or a written backup-and-restore path.
- Constraints live in the database: primary and foreign keys, `NOT NULL`,
  `CHECK`, unique indexes. The application is not the only guard.
- Timestamps are `timestamptz` in UTC. Money is `numeric`, never float.
- One role for migrations and a less privileged role for the application.
- No query built by joining strings with input.

## Checks

| Check                           | Tool                                     | Required from | Needs network |
|---------------------------------|------------------------------------------|---------------|---------------|
| Migrations apply from empty     | CI job on a fresh database               | standard      | no |
| Migrations reverse              | CI job: up, down, up                     | standard      | no |
| Models match migrations         | drift check in CI                        | standard      | no |
| Integration tests on the real engine | tests against a PostgreSQL container | standard      | no |
| Migration rehearsal on realistic data | staging step before release       | regulated     | yes |
| Query time budget               | timed tests on the critical queries      | regulated     | no |

## At skeleton

One migration that creates one table, applied by the pipeline to a fresh
database, reversed, and applied again.

## At plan

A task that changes the schema is flagged for agreement and names its
reverse path.

## At ship

Rehearse each new migration on a copy of realistic data and check it does
not lock or drop anything the running version still uses.
