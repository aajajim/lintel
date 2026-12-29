# 0038: A person sees the screens first and tries each plan

Date: 2026-12-29
Status: accepted

## Context

A person who delegates the building still answers for the result. Until now
they approved text: a spec that described screens in words, a plan, a review
record. They first saw the application when it was built. A page on which users
answer scenarios existed, with staged delivery only.

## Decision

- `/screens` draws the screens after the spec and before the code, as plain
  HTML and CSS in `docs/screens/`. `screens.py` puts them on one page to click
  through and refuses scripts and anything from the network.
- Approved drawings bind: the plan names them, builders match them,
  `ux-verifier` compares.
- Each plan has a `Test book:` line. `/try` writes the page, sorts the answers
  and prepares the next round. It uses the two scripts of staged delivery,
  which move to the core and keep their place in a project.
- `spec_check.py` checks both, since every project already runs it: no project
  has to change its check command.
- The next step waits for both. Without drawings or the line, nothing changes.

## Alternatives considered

- Drawing with the real component library: it needs a build, packages and a
  company's private registry before the first screen is seen.
- Comparing pictures of the drawing and of the built screen by script: every
  difference in data or font would be reported.
- A design tool: another account, and a second place for what is approved.
- A web application for the answers: a server, for one file a day.

## Consequences

- One more approval for a project with screens. It costs an hour and saves a
  rebuilt screen.
- A plan is merged later, by the time its person takes to try it.
- A drawing can promise what the library does not have. The front-end profiles
  ask for the component's name beside each drawing.
