# 0030: An alert becomes one record with one proposal

Date: 2026-12-29
Status: accepted

## Context

An alert that nobody turns into work is noise, and one that a machine turns
into work each time it repeats is worse. The text of an alert, or of an issue
about it, can also be written by someone who wants an agent to act on it.

## Decision

- `alerts.py` keeps one open record per alert. A repeat adds a line. A script
  decides this, not the agent.
- `triage` ends in exactly one proposal: a fix, a draft change, a corrected
  rule, or the evidence that is missing. It changes no code, has no access to
  production, and a person accepts or rejects.
- The script takes names, times and an address, checked by shape. It never
  copies an alert's text.
- In the starter, GitHub asks the machine over the SSH key it already has.
  The machine gets no credential for GitHub. An issue holds figures and no log
  line, since the repository may be public.
- A person starts `triage`.

## Alternatives considered

- The monitor calling GitHub: faster, but a token on the machine that serves
  the application.
- An agent started by the alert: needs an account and a budget of its own, and
  reads hostile text with nobody watching. It can be added in front of the
  same workflow.
- Records in the issues only: gone from the project's memory, and tied to one
  host.

## Consequences

- In the starter an alert takes up to half an hour to become an issue. This
  starts work; it does not wake anyone up.
- Two alerts with one cause give two records. The person links them.
