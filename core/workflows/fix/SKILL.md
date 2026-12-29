---
name: fix
description: Fix a defect by reproducing it, pinning it with a failing test tied to its acceptance criterion, correcting the cause and recording how it escaped. Use for a bug reported by a person, a test or production; with staged delivery, a defect in production goes through hotfix.
---

# Fix

Goal: the defect is gone, a test now fails if it comes back, and the
project knows why it was not caught.

## Steps

1. State the defect in one sentence: what the system should do, citing the
   acceptance criterion, business rule or service target, and what it does. If no
   criterion covers the behaviour, this is a gap in the spec, not a
   defect: stop and tell the user it needs a change document.
2. Reproduce it. Write down the exact steps or input. If you cannot
   reproduce it, stop and report what you tried.
3. Write a test that fails because of the defect, named with the
   criterion's identifier. Run it and show that it fails for that reason.
4. Find the cause, not the symptom, and make the smallest change that
   corrects it. If the change no longer fits in one sentence, or touches
   the structure, stop: it needs a plan.
5. Run the check command.
6. Add the test to the criterion's `Proved by:` line.
7. Commit: `fix: <what> (AC-n)`.
8. If a record in `docs/alerts/` asked for this fix, name the commit there.
9. Find the change that brought the defect in (`git blame`, `git log -S`)
   and the plan it built. In that plan's first record in `docs/reviews/`,
   add under `Risk:` the line
   `Found later: <blocking | minor>, <yyyy-mm-dd>, <what>`. Blocking means
   that it should have stopped the merge. If no record covers it, go on.
10. Add a row to `docs/lessons.md`: how the defect escaped (no test, a test
   that could not fail, a gap in the spec, a rule not enforced). The
   `retro` workflow acts on it if it is the second of its kind.

## Rules

- Never weaken a test to make the fix pass; `test_guard.py` reports it.
- A fix under a path marked `Human reads` in `docs/architecture.md` gets
  the `review` workflow before the merge. Elsewhere the person approving
  the merge reads the diff and the new test.

## Exit check

Show the command and its output.

- The new test failed before the change and passes after it.
- The check command passes.
- The criterion names the test; `docs/lessons.md` has the row.

## Then

Stop. A person approves the merge.
