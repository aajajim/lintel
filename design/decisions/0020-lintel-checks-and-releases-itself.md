# 0020: Lintel's own checks run in CI, and a tag is a release

Date: 2026-12-29
Status: accepted

## Context

Lintel asks its projects for blocking CI and tagged versions, and had
neither: its tests ran only when someone remembered to, and a project could
not install a named version other than by commit.

## Decision

- `tests.yml` runs the test suite on every pull request and on `main`, on
  the oldest Python the README promises and on the newest. One job,
  `Tests passed`, sums it up and is the check to require on `main`.
- A release is a tag `vX.Y.Z` on a commit of `main`, pushed by a person.
  `release.yml` then runs the tests again, has `scripts/release.py` verify
  that the tag, the version, the README and the changelog agree, and
  publishes a GitHub release with that version's changelog section.
- Actions are pinned by commit, and only the publishing job can write.

## Alternatives considered

- Tagging automatically on each merge or version change: a release would no
  longer be a person's decision.
- Requiring each Python job on `main`: the branch rule would have to be
  edited each time the list of versions changes.

## Consequences

- A tag that fails verification stays, without a release: it is deleted and
  pushed again once the cause is fixed.
- Pinned actions do not update themselves.
- Whether `main` refuses a failing change is a repository setting, which no
  file here can guarantee.
