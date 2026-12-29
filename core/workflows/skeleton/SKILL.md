---
name: skeleton
description: Build the empty but complete shell of a new project (one trivial end-to-end slice, all checks wired, CI and deploy path proven) before any feature. Use once per project, after the spec is approved.
---

# Skeleton

Goal: an application that does almost nothing, but does it through every
layer, passes every check, and can be deployed. Features come later and are
then verified against a path that is known to work.

Build no feature from the spec in this workflow.

## Steps

1. Read the spec (`docs/spec.md`, or `docs/spec/` for a spec split by
   area), `.lintel/manifest.json` and every profile document in
   `.lintel/profiles/`. If the spec, or a drawing in `docs/screens/`, is not
   approved, stop.
2. If a stack slot the spec needs has no profile (for example the spec has
   screens and no front-end profile is installed), stop and tell the user
   to add one with the installer. Do not choose a stack yourself.
3. Read `docs/setup.md` if the project has it: it answers what was chosen
   at setup, such as the design system, the CI and the hosting. Ask the user
   only what it and the profiles leave open, typically: where it will
   run and where staging is, the CI system, and each choice a profile says
   is made at this stage. Record the answers with the `decide` workflow.
4. If the project came from a starter (its first decision record says so),
   keep the structure, checks and pipeline it brought: in the steps below,
   verify those and build only what is missing. Otherwise create the project
   structure each stack profile describes.
5. Build one trivial slice through every installed slot: one entity from
   the spec, stored, served, displayed, with access denied by default. The
   theme takes the values at the head of `docs/screens/style.css` if it exists.
   Then apply the `At skeleton` section of every profile.
6. Wire every check the profiles require at the installed rigor level
   behind a single check command with two levels (see `The check command`
   in `.lintel/lifecycle.md`). `check` runs every check a profile marks
   `Needs network: no`, together with `python .lintel/tools/check.py`,
   `docs_check.py`, `spec_check.py` and `test_guard.py` from the same
   folder, and prints one line for each
   check it leaves out. The skeleton's own code is documented to the
   standard in `Documents that stay true`: it is what builders copy. `check --full` adds
   those marked `Needs network: yes`. Run `check` in a pre-commit hook and
   `check --full` in CI.
7. Turn each invariant in `docs/domain/invariants.md` into a constraint or
   a test where the skeleton's one entity allows, and fill in its
   `Enforced by` column. Leave the others marked `not yet enforced`.
8. Prove the guardrails. For each rule a profile says is enforced
   automatically, break it once on purpose, see the check fail, and revert.
   Do the same for the layers in `What is enforced, and by what` of
   `.lintel/lifecycle.md`: try to edit a file under `.lintel/` and to read
   a secret file with the coding tool, delete a test without declaring it,
   and, where the tool holds an agent back on a failing check, leave a
   failing change uncommitted. Then ask the user to open a session with
   `python .lintel/tools/confined.py start <tool>` and to run
   `python .lintel/tools/confined.py` in it: it must say `Confined`. Record
   what each tool in use did and did not stop in a decision record.
9. Deploy the skeleton to staging through CI. If no staging environment
   exists yet, run it from containers with production-like settings and
   record the gap as an open item in a decision record.
10. Connect each service target of the spec to an alert that fires when the
    target is being missed, and that reaches a person without anyone
    looking. The rule names the target's identifier; write the rule's file
    in the target's `Alert` column. Then stop the deployed service, see the
    alert, and start it again.
11. Fill in the commands in `AGENTS.md`, both levels of the check command
    included. Keep it short.
12. Add `.worktrees/` and `status.html` to `.gitignore`: the first holds the
    working trees of builders that run in parallel; the second is the page written by
    `python .lintel/tools/status.py`, regenerated at will, never committed.
13. Write `README.md` for a person who has never seen the project: what it
    is in two sentences, what must be installed, how to install, run and
    check it, where settings come from, and a pointer to
    `docs/architecture.md`. Then follow it yourself from a fresh clone.
14. Fill in `docs/architecture.md` from its template, for the skeleton as
    it stands: the context from the spec and the integration contracts,
    the building blocks and their allowed dependencies from the profiles'
    layer rules, the Map with one row per folder created, the entities
    known so far, the one flow the skeleton has. Replace every example
    diagram; leave none of the template's placeholders.

## Exit check

Show the command and its output for each line; a statement is not evidence.

- A fresh clone, following only the README, passes `check`.
- `python .lintel/tools/docs_check.py` passes, and fails when a folder is
  added beside those in the architecture Map.
- `check` passes with the network off, and names each check it left to
  `check --full`.
- CI, which runs `check --full`, is green on the main branch.
- The end-to-end path works against the deployed or containerised skeleton.
- Each automatically enforced rule of each profile was seen to fail when
  broken.
- No secret is in the repository; the secret scan passes.
- The tool settings Lintel requires are in place (`check.py` says so) and
  each was seen to stop what it should, for each coding tool in use.
- Stopping the service raised its alert, and every service target names one.
- Rolling back to the previous version has been done once.

## Then

Stop. Tell the user the skeleton is ready and that slice 1 of the spec is the
next piece of work, in a fresh session.
