# Database: Oracle

## Conventions

- Every schema change is a migration in version control, applied by the
  pipeline, never by hand.
- Each migration has a reverse, or a written backup-and-restore path. Most
  schema statements commit implicitly, so a failed migration can leave a
  partial state: keep each migration to one logical change.
- Constraints live in the database.
- Identifiers stay within the engine's length limit and are unquoted.
- An empty string is stored as null; never rely on telling them apart.
- Timestamps are stored with time zone, in UTC. Money is `NUMBER` with an
  explicit scale.
- Bind variables always; no query built by joining strings with input.

## Checks

| Check                           | Tool                                      | Required from | Needs network |
|---------------------------------|-------------------------------------------|---------------|---------------|
| Migrations apply from empty     | CI job on a fresh schema                  | standard      | yes |
| Integration tests on the real engine | CI job against an Oracle container or a licensed test instance | standard | yes |
| Models match migrations         | drift check in CI                         | standard      | no |
| Migration rehearsal on realistic data | staging step before release         | regulated     | yes |

Fast unit tests may run without a database, but nothing that touches SQL is
considered tested until it has run on Oracle.

## At skeleton

One migration that creates one table, applied by the pipeline, plus the
Oracle integration job in CI. Record how the test instance is provided.

## At plan

A task that changes the schema is flagged for agreement and names its
reverse path.

## At ship

Rehearse each new migration on a copy of realistic data.
