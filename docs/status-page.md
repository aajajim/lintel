# Seeing where the project stands

The page that shows what is built and what waits for you.

![The status page is built from the files the lifecycle already writes: brief, domain, spec, decisions, plans, changes, releases, outcomes and the git history go into status.py, which writes one page showing what is waiting for you, the stages, the criteria, the plans and recent commits](../assets/status.svg)

While agents build, you do not have to read plans and git logs to know
where things are:

```
python .lintel/tools/status.py            writes status.html; open it in a browser
python .lintel/tools/status.py --watch    rewrites it every minute; the page reloads by itself
python .lintel/tools/status.py --text     a few lines, for a terminal or an agent's report
python .lintel/tools/status.py --json     the same data, for another tool
```

The page shows, top to bottom:

| Section | What it tells you | Read from |
|---|---|---|
| Next step | the workflow to run now, or what to approve, and why | everything below |
| Waiting for you | drafts and screens to approve, plans to try, plans blocked, plans reviewed and waiting for the merge, releases not signed off, production results due or to confirm, gaps with no follow-up, alerts with no proposal or with one to decide, failed releases not restored, open questions, lessons with an action not done | `Status:` lines, plans, `docs/reviews/`, `docs/outcomes/`, `docs/alerts/`, `docs/lessons.md` |
| Yours to try | the drawn screens, and per plan its test book: to try, to sort or accepted, with a link to the page | `docs/screens/`, `docs/trials/` |
| Lifecycle | each of the eight stages: done, in progress or not started | brief, domain, spec, decisions, `AGENTS.md`, plans |
| Acceptance criteria | how many are in a plan, built, and proved by a test, in total, per slice and per area | the spec, plan tasks, commit messages, `Proved by:` lines |
| Plans | tasks done out of total, the task being built and since when, the last note and commit | `docs/plans/` and git |
| Flow | per plan: tasks handed to a second builder, tasks that failed or were blocked, review rounds and the last verdict, days from the first task to done, cost | Progress notes, `docs/reviews/`, the `Cost:` line `cost.py --write` puts in a plan |
| Delivery | over 90 days: releases and how many a week, how many failed, the median time to restore the service, the median time from a plan's first task to its release | `docs/release-log.md` |
| Releases | status, scenarios passed and failed, signed off or not (staged delivery) | `docs/releases/` |
| Outcomes | measures met, missed and undecided, per reading of production results | `docs/outcomes/` |
| Documents for a newcomer | when `README.md` and `docs/architecture.md` last changed, and how many commits came since | git |
| Changes, recent commits | what is proposed, what just happened, on which branch | `docs/changes/` and git |

Nothing is recorded by the script: every figure is read again from `docs/`,
`AGENTS.md` and the git history each time it runs, so the page cannot drift
from the work. It needs Python 3.10 or later and nothing else, and the page
is one self-contained file. `/skeleton` adds `status.html` to `.gitignore`.

`/run` writes a line in the plan's Progress notes when a task starts, is
retried, fails twice or is blocked (`task 3 started`); that is what makes
a task visible while it is built and feeds the Flow figures.

What it does not show: work that is not in this working tree, and CI
results. Domain, Design and Skeleton have no approval line in their files,
so they count as done once a later stage has started.
