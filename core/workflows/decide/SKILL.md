---
name: decide
description: Record a decision between real alternatives as a short decision record, and turn it into an enforced check where possible. Use whenever a choice is made that the code alone will not explain.
---

# Decide

Goal: a record in `docs/decisions/` that lets someone, months later and
without this conversation, understand what was chosen and why.

## Steps

1. Search `docs/decisions/` for an existing record on the same subject. If
   one exists, this decision supersedes it; do not write a parallel one.
2. If the user has not yet chosen, lay out the alternatives with what each
   makes easier and harder, give a recommendation, and wait for the choice.
3. Write the record from the template, with the next free number. State the
   alternatives that were rejected and the reason for each.
4. If the decision replaces an older one, set the older record's status to
   `superseded by NNNN`. Never delete or rewrite an old record.
5. If the decision is a rule that must always hold, add or update the check
   that enforces it (lint rule, import contract, test, CI step) and name
   that check in the record. A rule with no check is a wish.
6. Add a line to `AGENTS.md` only if an agent needs to know this in every
   session. Most decisions do not qualify.

## Exit check

- The record names at least one rejected alternative and why.
- Consequences include at least one cost, not only benefits.
- Any superseded record points to this one.
- A rule that must always hold is backed by a check, or the record says why
  it cannot be.
