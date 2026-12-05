---
name: run
description: Execute an approved plan from start to finish by handing each task to a fresh builder agent, verifying each result, then calling the reviewers. Use instead of opening one session per task by hand.
---

# Run

Goal: every task of the plan built, each in its own fresh context, each
verified by you, then reviewed. You coordinate; you write no code yourself.

Keep your own context small. From each agent keep its short report and
nothing else.

## Before starting

1. Read the plan. If it is not approved, stop.
2. Confirm the working tree is clean and the check command passes. If it
   does not, stop: the baseline must be green before tasks are added to it.

## For each unfinished task, in order

3. Hand the task to a `builder` agent. Give it the plan path and the task
   number, nothing more. Wait for it to finish.
4. Verify the result yourself. Run the check command, confirm the commit
   exists and the task is marked done in the plan. Do not rely on the
   builder's report.
5. If the builder returned BLOCKED because it needs a decision or an
   approval, stop and ask the user. Agents cannot ask; you can.
6. If verification fails, hand the same task to a new builder once. It will
   read the Progress notes left by the first. If it fails again, stop and
   report to the user what was tried.

## When all tasks are done

7. Call the reviewers, which may run at the same time because none of them
   writes:
   - `reviewer`, always;
   - `security-reviewer`, if the change touches authentication,
     permissions, input, files, dependencies, secrets or configuration;
   - `ux-verifier`, if the change touches a screen;
   - any further review a profile's `At review` section requires.
8. Turn each blocking finding into a new task at the end of the plan, run
   those tasks as above, and review again. After two rounds with blocking
   findings remaining, stop and report.
9. Report to the user: tasks done with their commits, findings by rank, and
   the verdict. Do not merge and do not ship.

## Building tasks in parallel

Tasks run one after another unless the plan marks them `[parallel]`. For
tasks so marked:

- give each builder its own git worktree and branch;
- when they finish, merge the branches one at a time and run the check
  command after each merge;
- on the first conflict or failed check, stop running in parallel and
  continue one task at a time.

Never run in parallel two tasks that touch the same file, a migration, or a
shared component, whatever the plan says.

## Without agent support

If the tool cannot start separate agents, do not simulate them in one
session. Tell the user to run the `build` workflow once per task, each in a
fresh session, then the `review` workflow.

## Exit check

- Every task is marked done and has a commit, or the run stopped with a
  stated reason.
- The check command passes on the final state, run by you.
- The reviewers' findings and verdict are reported as they gave them.
