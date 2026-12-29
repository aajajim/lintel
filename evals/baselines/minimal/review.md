---
name: review
description: Review a finished change against the spec and the plan from a fresh context, and report ranked findings without fixing them. Use when a plan is complete and before merging.
---

# Review

Review the diff against the main branch, using the spec, `docs/domain/` and
the plan. Change no code. Write what is wrong, ranked blocking, should fix or
minor, in a record made from `.lintel/templates/docs/reviews/review.md` as
`docs/reviews/<plan number>-<name>.md`.
