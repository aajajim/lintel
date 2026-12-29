# Delivery: progressive

Each change goes to production on its own, as with continuous delivery, but
a small share of the users gets it first. The pipeline compares what they
meet with the spec's service targets, and either gives it to everyone or
takes it back. Nobody has to be awake for the second.

## Conventions

- One main branch, short-lived branches, staging before production, and the
  same build in both.
- **Two versions run at once.** The version in service and the one being
  tried share the database, the queues and the caches. Every change must
  work beside the version before it: a schema, a message, a stored value or
  a cookie changes in two releases, adding first and removing later.
- **A user stays on one version** while it is being tried, wherever the
  service can recognise them.
- **The machine decides on figures, not on opinion.** The version being
  tried is taken back when it breaks a service target, stops being healthy,
  or cannot be judged because too few requests reached it.
- **Taking back needs nobody and no rebuild**: the version in service never
  stopped. It does not undo what the tried version wrote.
- What users should see only later is hidden behind a switch. A share of
  the traffic tests a release; it does not decide who gets a feature.

## Checks

| Check | Enforced by |
|---|---|
| A version that breaks a target is taken back | a rehearsal in CI with a version that has a planted defect |
| The version before works beside this one | CI job: migrate, then run the previous release's tests |
| Each service target is watched for the version being tried | an alert rule of its own, tested, separate from the service's |
| Production receives the build that passed staging | the pipeline compares the build record |

## At spec

Ask how many requests an hour production gets. Under about 200 an hour a
small share is too few to judge by: recommend `delivery/continuous`.

## At skeleton

Agree with the user, and write in a decision: the first share (10 in 100
to begin with), how long it is watched, and the fewest requests that can
judge it. The time must let that share send those requests at a quiet
hour. Then prove both ways once: a version with a planted defect is taken
back, and a good one is put in service with no request failing.

## At plan

For each task that changes a schema, a message, a stored value or an
interface, state how the version before keeps working at the same time.
Plan the removal as a later plan.

## At review

Something the version before cannot read or run on is a blocking finding.

## At ship

- In step 10, the pipeline deploys with the agreed share and time. The
  person who triggers it does not have to watch.
- A version that was taken back gets a row in `docs/release-log.md`:
  `failed`, with the time it was tried and the time it was taken back. Then
  run `triage` with the target it broke.
- Never raise the share, shorten the time or loosen a rule to let a version
  through.

## At triage

A version that was taken back is no longer failing anyone: skip step 2. Ask
for the figures of the version being tried, not those of the service.

## At amend

A changed service target changes the rule for the version being tried too.

## When adopted

1. Check that production has the traffic the `At spec` section asks for.
2. Put a point that can divide the traffic in front of the service, if
   there is none. A project made from the Python starter has one.
3. Do what `At skeleton` says.
4. List what the version in service could not run beside today, such as an
   unfinished two-step migration, and finish that first.
