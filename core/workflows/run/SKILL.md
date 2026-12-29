---
name: run
description: Execute an approved plan from start to finish by handing each task to a fresh builder agent, verifying each result, then calling the reviewers. Use from the session the person opened, instead of opening one session per task by hand.
---

# Run

Goal: every task of the plan built, each in its own fresh context, each
verified by you, then reviewed. You coordinate; you write no code yourself.

Keep your own context small. From each agent keep its short report and
nothing else.

## Who coordinates

You are the session the person opened. Only that session can start builder
and reviewer agents and ask the person a question. If you were yourself
started as an agent by another session, you cannot do either: build
nothing, and return a report saying that `run` must be started from the
main session.

## Before starting

1. Read the plan. If it is not approved, stop.
2. Run `python .lintel/tools/confined.py`. If it says the session is not
   confined, stop: show what it printed and the command that opens a
   confined session. Go on only if the user says they will watch and
   approve each step.
3. Confirm the working tree is clean and the check command passes. If it
   does not, stop: the baseline must be green before tasks are added to it.

## For each unfinished task, in order

4. Add one line under Progress in the plan, in exactly this form, with the
   current date and time: `- 2026-03-09 14:05 task 3 started`. Do not
   commit it on its own; the builder's commit carries it. It is what lets
   `.lintel/tools/status.py` show the task being built.
   Then hand the task to a `builder` agent. Give it the plan path and the
   task number, nothing more. Wait for it to finish.
5. Verify the result yourself. Run the check command, confirm the commit
   exists and the task is marked done in the plan. Do not rely on the
   builder's report.
6. If the builder returned BLOCKED because it needs a decision or an
   approval, add the line `- <date> <time> task <n> blocked` under
   Progress, stop and ask the user. Agents cannot ask; you can.
7. If verification fails, add the line `- <date> <time> task <n> retried`
   under Progress and hand the same task to a new builder once. It will
   read the Progress notes left by the first. If it fails again, add the
   line `- <date> <time> task <n> failed` under Progress, stop and report
   to the user what was tried.

## When all tasks are done

8. If the project has hidden scenarios (`docs/architecture.md` or
   `AGENTS.md` says so), have them run before any review: a confined session
   cannot read them, so ask the user to run
   `python .lintel/tools/scenarios.py`, or read its output in CI. For each
   criterion that failed, add a task: "AC-n fails a hidden scenario: hold
   the code against the criterion and its rules, and correct it". That is
   all a builder may learn. When the builder finds that the code does what
   the spec says, stop and ask the user: the scenario may be wrong, or the
   spec unclear.
9. Call the reviewers, which may run at the same time because none of them
   writes:
   - `reviewer`, always;
   - `security-reviewer`, if the change touches authentication,
     permissions, input, files, dependencies, secrets or configuration;
   - `ux-verifier`, if the change touches a screen;
   - any further review a profile's `At review` section requires.
10. Save each reviewer's record unchanged in `docs/reviews/`, as the
   `review` workflow names it, with the result of the hidden scenarios
   added, and commit it.
11. Turn each blocking finding into a new task at the end of the plan, run
   those tasks as above, and review again. After two rounds with blocking
   findings remaining, stop and report.
12. Do the `retro` workflow for this plan: it is short, and you hold the
    facts it needs.
13. If the plan's `Test book:` line names a folder, prepare the page with
    the first part of the `try` workflow.
14. Report to the user: the page to open and how to start the application,
    tasks done with their commits, the path of the review record, findings by
    rank, the verdict and the lessons recorded, then the output of `python .lintel/tools/status.py --text`. Do not
    merge and do not ship.

## Building tasks in parallel

Tasks run one after another unless the plan marks them `[parallel]`. The
mark is a permission, not an obligation: on a machine with few cores, or
when the check command is slow, run them one after another too. For tasks
so marked that you do run in parallel:

- commit their `started` lines before creating the worktrees, so each
  worktree has them and the merges do not conflict on the plan;
- give each builder its own git worktree and branch, inside the project
  under `.worktrees/` (in `.gitignore`): a confined session cannot write
  beside the project;
- when they finish, merge the branches one at a time and run the check
  command after each merge;
- on the first conflict or failed check, stop running in parallel and
  continue one task at a time.

Never run in parallel two tasks that touch the same file, a migration, or a
shared component, whatever the plan says.

## When agents cannot be started

Two cases: the tool has no separate agents, or you are not the session the
person opened (see `Who coordinates`). In both, do not simulate builders
in one session: a builder's value is its fresh context. Stop, and tell the
user either to start `run` from the main session, or to run the `build`
workflow once per task, each in a fresh session, then the `review`
workflow.

## Exit check

- Every task is marked done and has a commit, or the run stopped with a
  stated reason.
- The check command passes on the final state, run by you.
- The reviewers' findings and verdict are reported as they gave them.
