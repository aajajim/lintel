---
name: domain
description: Capture the business domain of a project (vocabulary, rules, invariants that must never be broken, actors and roles) before the spec is written. Use after frame, for any project, and again whenever the vocabulary or rules change.
---

# Domain

Goal: four short files in `docs/domain/` that give every later session the
same understanding of the business: the words, the rules, what must never
happen, and who does what.

Write no code and choose no technology. Use the user's words, not yours.

## Steps

1. Read `docs/brief.md`. If it is not approved, stop.
2. Collect what already exists. Ask the user for documents, procedures,
   screens of current tools, sample files. Read them before asking
   questions they already answer.
3. Build the glossary. For each term the user uses: one definition in one
   or two sentences, an example, and the terms it must not be confused
   with. When two words mean the same thing, pick one and list the other as
   a synonym. When one word means two things, split it. Ask whenever a term
   is unclear; do not infer a definition.
4. Write the business rules. Each rule gets an identifier (`BR-1`), a
   statement, one worked example and one edge case, and its source (a
   person, a document, a regulation).
5. Extract the invariants: the few rules that must hold at all times and
   that no feature may break. Write each so that a test or a database
   constraint could check it. Keep this list short; it is read at the start
   of every session.
6. List the actors: each role, what it is responsible for, what it may see
   and do, and what it must never be able to do. Include other systems that
   act on the data.
7. Apply the `At domain` section of every profile in
   `.lintel/profiles/`.
8. Show the four files and ask for approval or corrections.

## Exit check

- Every term used in the brief is in the glossary, defined once.
- Every business rule has an example and a source.
- Every invariant is specific enough to be checked automatically.
- Every actor has at least one thing it must not be able to do, or a
  statement that there is none.
- The user has approved the files.

## Then

Stop. Tell the user to start a fresh session and run the `spec` workflow.

## Later changes

A new term or rule discovered during later work is added here first, then
used. Changing or removing an existing rule or invariant goes through the
`amend` workflow, because built work depends on it.
