# 0001: A generic core with selectable profiles

Date: 2026-12-05
Status: accepted

## Context

The first version carried one stack and its conventions inside the core.
Projects differ in stack, in how strict they must be, in how they deliver
and in the data patterns they need, and a framework meant to be shared
cannot assume any of these.

## Decision

The core (lifecycle, workflows, agents, templates) knows nothing about a
stack, a business field or a project. What differs lives in profiles of
five kinds: stack by slot, rigor, delivery, data pattern, domain. Profiles
change what workflows do only through sections named `At <stage>`, which
each workflow applies; they add steps and never remove one.

## Alternatives considered

- Conditions inside core workflows ("if Angular, then..."): every new stack
  would change the core.
- One template repository per stack: the shared process would be copied and
  would drift.

## Consequences

- A new stack or pattern is a folder, with no change to the core.
- Agents read one more level of documents, so profiles must stay short.
- A hook can only add; a profile that needs to remove a core step cannot.
