---
name: integrate
description: Define the contract with one external system (interface, field mapping, error handling, idempotency, reconciliation) as a document, before any integration code is written. Use once per external system the project exchanges data with.
---

# Integrate

Goal: `docs/integrations/NNN-name.md`, complete enough that the integration
can be built and tested without access to the other system's team.

Write no code. One document per external system; run this workflow again
for each.

## Steps

1. Read the spec (`docs/spec.md`, or `docs/spec/` for a spec split by
   area), `docs/domain/` and the existing documents in
   `docs/integrations/`.
2. Collect what exists: interface documentation, sample messages or files,
   an account on a test environment. Ask for real samples; a described
   format is not a sample.
3. Interview the user, one question at a time, and fill the template:
   - **Purpose and direction.** What flows which way, triggered by what,
     how often, and who owns the other side.
   - **Interface contract.** Transport, authentication, operations or file
     layout, versioning, limits, and the test environment.
   - **Mapping.** Field by field, from their term to the glossary's term,
     with type, unit, format and transformation. Name what has no
     counterpart on either side.
   - **Errors.** For each failure (unreachable, timeout, rejected, partial,
     malformed, duplicate): what the system does, what the user sees, who
     is alerted, how it is retried.
   - **Idempotency.** The key that identifies one exchange, and what
     happens when the same exchange arrives or is sent twice.
   - **Reconciliation.** How both sides are proven to agree: what is
     counted or summed, how often, and what happens on a difference.
   - **Security.** Classification of the data exchanged, and where
     credentials live.
4. Add to the spec the acceptance criteria this integration needs, with the
   next free numbers (in the area the integration serves, for a spec split
   by area), and cite them in the document.
5. Record as decisions any choice between real alternatives, with the
   `decide` workflow.
6. Apply the `At integrate` section of every profile in
   `.lintel/profiles/`.
7. Show the document and ask for approval.

## Rules for the build that follows

- Each external system is reached through exactly one adapter. Its client
  library is used there and nowhere else, other adapters included, and a
  check enforces it. The check is proved once by using the library from
  another adapter and seeing it fail.
- Tests run against a recorded or simulated version of the other system
  built from the real samples, never against its production.
- The reconciliation is a test that can be run, and it runs on a schedule
  in production.

## Exit check

- Every field exchanged is mapped, or listed as unmapped with a reason.
- Every failure in the list has a defined behaviour.
- The idempotency key is named.
- The reconciliation states what is compared and how often.
- At least one real sample is stored with the document or referenced.
- The user has approved the document.

## Then

Stop. The integration is built through the normal `plan` and `run` loop.
