# Pattern: row-level security for multi-tenancy

## Do not use when

Each tenant has its own database or schema, or there is only one tenant.

## Conventions

- Every tenant-owned table carries the tenant key, not null, and it is part
  of every unique constraint and foreign key.
- Isolation is enforced by row-level security policies in the database, on
  every tenant-owned table, for reads and writes. Application filters are
  not the guard.
- The tenant for a request is set on the database session from the
  verified identity, at one place, and cleared when the connection returns
  to the pool.
- The application's database account cannot bypass the policies. Migrations
  use a different account.
- Work that legitimately spans tenants (administration, reporting) uses a
  separate, named path with its own account, and every use is logged.
- Caches, files, search indexes, exports and background jobs carry the
  tenant too; the pattern covers them, not only the tables.

## Checks

| Check                                              | Enforced by |
|----------------------------------------------------|-------------|
| Every tenant-owned table has a policy              | schema test listing tables without one |
| A request for tenant A returns nothing from B      | tests per table, reads and writes |
| No tenant set means no rows, not all rows          | test        |
| Session tenant is reset between requests           | pool test   |

## At spec

Name the tenant concept in the domain's terms. List each tenant-owned
entity in the spec's `Data patterns` table; entities not listed are shared
by all tenants, so say for each shared entity why that is safe. Describe
every cross-tenant action.

## At review

Check new tables for the tenant key and a policy, and new jobs, caches and
exports for tenant scoping.

## When adopted

Plan the tenant key on every tenant-owned table, with the rule that assigns
existing rows to a tenant, confirmed by the user. Turn the policies on in a
release of their own, after the isolation tests pass on a copy of the data.
