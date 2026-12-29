# Review: plan <NNN> <name>

Date: <yyyy-mm-dd>      Round: <1 | 2>      Reviewer: <reviewer | security-reviewer | ux-verifier>
Verdict: ready to merge | not ready
Risk: low | medium | high      Because: <the reasons `python .lintel/tools/risk.py` printed>

For the person approving the merge. Read this and the diff, not an agent's
summary of either.

## What changed

<n> lines of logic in <n> files (`python .lintel/tools/change_size.py`). Limit: <n>, or: mechanical plan, no limit.

## Read these yourself

Files under a `Human reads` path of `docs/architecture.md`, and any
migration, new dependency or change to a public interface.

- `<path>`: <why>

## Criteria

| Criterion | Test | Would it fail without the behaviour | Failure path tested |
|-----------|------|--------------------------------------|---------------------|

## Checks run by the reviewer

| Check | Command | Result |
|-------|---------|--------|
| Check command | | |
| End-to-end tests | | |
| Test changes | `python .lintel/tools/test_guard.py` | |
| Hidden scenarios | `python .lintel/tools/scenarios.py`, run by a person or CI | <passed> of <total> criteria; failed: <AC-n, or none>, or: none written |
| Mutation, changed files | | <killed> of <total>; survivors below |
| Documentation of the code | the profile's documentation checks | |

## Findings

| Rank | File and line | What is wrong | When it fails |
|------|---------------|---------------|---------------|

## Not verified

What this review did not or could not check.
