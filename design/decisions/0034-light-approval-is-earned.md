# 0034: Light approval is earned by the project, and given by a script

Date: 2026-12-29
Status: accepted

## Context

Every change waits for the same approval, whatever it can break. Waiting on
small ones costs a person's attention; dropping the approval on trust would
cost more. The plan asked for 50 recorded reviews first, with no blocking
defect found later in a change rated low.

## Decision

- `approval.py` decides, with every reason, and holds the evidence rule itself:
  the 50 are counted in each project, not once for Lintel.
- It is off until a person turns it on in `docs/light-approval.md`, with a
  limit. Settings, plan, profiles and evidence are read from the main branch.
- Only the pipeline merges, running the main branch's copy of the script. An
  agent never does.
- A document a person approves is never eligible, nor is a plan that was not
  approved on the main branch before.
- `fix` records in the old review that a defect was found later. One blocking
  defect in a low-risk change starts the count again.
- `rigor/regulated` forbids it with one line that any profile can use.

## Alternatives considered

- One count over all projects: a safe project would vouch for another.
- Letting the reviewing agent decide: it can be talked into it.
- Approving in batches: still a person per change, only later.

## Consequences

- No project can use it soon. That is intended.
- The review record is written by an agent, and the script cannot tell whether
  it is true. The limit and the reading afterwards are what is left.
- A defect nobody records keeps the evidence too good.
