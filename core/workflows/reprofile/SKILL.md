---
name: reprofile
description: Add, remove or replace a profile in a project that is already running (a data pattern the spec now needs, a stricter rigor level, a move from continuous to staged delivery, a different stack slot) and bring the existing project in line with it. Use whenever the installed profiles must change after the project has started.
---

# Reprofile

Goal: the new selection of profiles installed, the reason recorded, and a
plan for whatever in the existing project does not yet match.

Change no application code in this workflow.

## Steps

1. State the change with the user: which profile is added, removed or
   replaced, why now, and what it should apply to. Read the candidate's
   entry in `.lintel/catalogue.md`, including when not to use it.
2. If the change follows from a change to the brief or the spec, stop and
   use the `amend` workflow first; it will come back here.
3. Record the decision with the `decide` workflow.
4. Make sure the working tree is clean, then run the installer:
   `python <framework>/scripts/install.py . --add <id>` or `--remove <id>`.
   Adding a profile of a kind that allows only one (a stack slot, rigor,
   delivery) replaces the current one. If the project has `docs/setup.md`,
   write the new choice there too. Commit the result on its own.
5. Read the new profile document in `.lintel/profiles/`. If it has a
   `When adopted` section, apply it.
6. Compare the project as it is with the profile's conventions, structure
   and checks. List every difference as a gap. Do not fix anything yet.
7. For a data pattern, add a row to the spec's `Data patterns` table (in
   `docs/spec.md`, or in `docs/spec/README.md` for a spec split by area)
   for each entity it applies to, with the reason. A pattern
   applies to named entities, never to the whole project by default.
8. Propose how each new check is turned on: at once if the project already
   passes it, otherwise in a mode that accepts today's violations as a
   baseline and rejects new ones.
9. Write one plan with the `plan` workflow that closes the gaps, in this
   order: environments and pipeline, checks, data migrations, code. Ask for
   approval.
10. Update the commands in `AGENTS.md` if they changed.

## When a profile is removed

List what the profile was enforcing and say, for each rule, whether another
profile still covers it or it is being given up. Giving up a rule is part
of the decision record. Files the profile created in the project are kept.

## Exit check

- `.lintel/manifest.json` shows the new selection, committed on its own.
- A decision record states why, and what the profile applies to.
- Every gap between the project and the new profile is in the plan, or
  recorded as accepted with a reason.
- No application code was changed.

## Then

Stop. The plan is built through the normal `run` loop, in a fresh session.
