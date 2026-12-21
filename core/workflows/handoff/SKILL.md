---
name: handoff
description: Close a session cleanly by writing the state of the work into the repository so a fresh session can continue with no other context. Use when stopping mid-task, when a session has grown long, or after repeated failed attempts.
---

# Handoff

Goal: everything a fresh session needs is in files. Nothing that matters
lives only in this conversation.

## Steps

1. Write a dated entry under Progress in the current plan. If there is no
   plan, write `docs/handoff.md`. Cover:
   - the goal of the task, in one sentence;
   - what is done, what is half done, what is not started;
   - what was tried and ruled out, and why, so it is not tried again;
   - the current failure, with the exact command and the relevant output;
   - constraints and preferences the user stated during the session;
   - the next concrete step;
   - the output of `python .lintel/tools/status.py --text`, as the
     picture of the project at the time of the handoff.
2. Move any decision taken during the session into `docs/decisions/` using
   the `decide` workflow.
3. Deal with uncommitted work. Commit what passes the check. Put work in
   progress on a branch with a commit message that starts with `WIP`, and
   name the branch in the entry. Leave nothing only in the working tree.
4. Read the entry back as if you knew nothing else. Add what is missing.

## Resuming

A session that resumes work starts by reading the plan's Progress section or
`docs/handoff.md`, then the files it names, before doing anything else.
Delete `docs/handoff.md` once its content has been acted on.

## Exit check

- The entry names the next step and the exact failing command, if any.
- Approaches already ruled out are listed.
- `git status` shows a clean working tree.
