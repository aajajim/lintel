---
name: compliance
description: Security and compliance review at three points (when a spec is written, when a change is built, before a release) covering sensitive data, traced architecture decisions and recorded human approval. Use in projects with the regulated rigor profile.
---

# Compliance

Goal: at each of three points, evidence that sensitive data is known and
protected, that architecture decisions are recorded, and that a named
person has approved what goes to production.

Say which mode you are running. Change no code.

## Spec mode: when a spec or change document is written

For a spec split by area, review the area files written or changed and the
index.

1. List every entity and field the spec introduces or changes.
2. Check each against `docs/compliance/data-classification.md`. Add the
   missing ones by asking the user for the class, the owner, the retention
   period and who may see it. Do not guess a classification.
3. For each field classified as sensitive or restricted, check the spec
   states: which roles may read it and write it, whether access is logged,
   how long it is kept and how it is deleted, and whether it may leave the
   system through an export, a report or an integration.
4. List what the spec is missing as open questions.

Exit check: every field in the spec is classified; every sensitive field
has access, logging, retention and export rules.

## Build mode: when a change is reviewed

1. From the diff, list the fields read, written, logged, exported or sent
   to another system.
2. For each sensitive or restricted field, check the code against the
   spec's rules: access enforced in the back end, access logged where
   required, absent from logs, error messages, test data and fixtures.
3. Check that every architecture decision the change depends on has a
   record in `docs/decisions/`, dated before the change.
4. Check that every commit carries the trailers.
5. Report findings with file and line, ranked blocking, should fix or
   minor.

Exit check: each sensitive field touched by the diff is traced to the rule
that governs it; missing records and trailers are reported as blocking.

## Release mode: before production

1. Assemble the evidence for the release: the changes and plans included,
   the review and security verdicts, CI results on the released commit,
   scan results, migration rehearsal, and the rollback procedure.
2. Add an entry to `docs/compliance/release-approvals.md` with that
   evidence and an empty approval line.
3. Ask the named approver to review it and record the approval. Only a
   person fills in the approver's name and date; never write an approval
   yourself.
4. Stop until the approval is recorded.

Exit check: the approvals file holds an entry for this release with a named
approver and a date, written by a person.
