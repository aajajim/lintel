# Delivery: continuous

Each change goes to production on its own, through the `ship` workflow, as
soon as it is reviewed.

## Conventions

- One main branch. Short-lived branches per plan, merged after review.
- Before the first production release, the project may run locally only.
  The deploy path is still proven at the skeleton stage, from containers
  with production-like settings, so the first release is not the first
  deployment.
- Once there is a production, a staging environment mirrors it and every
  change passes through it.
- The same build that passed staging is the one deployed to production.
- Unfinished work that must merge is hidden behind a switch, off in
  production.

## When to move on

Move to `delivery/staged-release` when there is a production to protect:
typically right after the first release, when users must test a set of
changes together before they go live, or when a release needs a business
sign-off. The move is made with the `reprofile` workflow and can happen at
any time.
