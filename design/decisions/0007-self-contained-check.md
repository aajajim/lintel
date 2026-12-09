# 0007: Every project carries its own check of the framework's files

Date: 2026-12-09
Status: accepted

## Context

`install.py --check` verifies that nobody edited the framework's files in
a project, but it runs from a Lintel checkout. A project's CI would have to
fetch Lintel, at the right version, to run it, which most will not do; the
rule "never edit `.lintel/` by hand" then stays a sentence instead of a
check.

## Decision

- The core ships `core/tools/check.py`, installed in every project at
  `.lintel/tools/check.py`. It uses the Python standard library only
  (3.10 or later) and needs no Lintel checkout.
- The manifest records a sha256 of every owned file under a new `sha256`
  key, beside the existing `managed` list, which is kept so that the
  manifest stays readable by older installers. Hashes are taken with
  Windows line endings read as LF, so a checkout that converts line endings
  is not mistaken for a hand edit.
- `check.py` reads the manifest and prints one line per owned file that is
  missing or modified, then exits 1. It never looks at a file the manifest
  does not list, so project files are never reported. A manifest without
  hashes (written before 0.7.0) makes it exit 2 with a message saying the
  project must be updated with the installer once.
- `install.py --check` keeps the full check: it compares against what the
  Lintel in use would install, so it also reports stale files and an older
  framework version. It shares the hash function and the file comparison
  with `check.py`, which it loads from `core/tools/`, and also reports a
  manifest whose hashes are missing or out of date.
- The `skeleton` and `adopt` workflows put `check.py` in the project's
  single check command.

## Alternatives considered

- Making `install.py --check` easier to fetch in CI (a pinned download or a
  package): still a network dependency and a second version to keep in
  step with the one the project was built with.
- Storing the hashes in a separate file: one more file to keep in step with
  the manifest, for no gain.
- Comparing against the profiles' source files: the project does not have
  them, and the agents are translated per tool, so their installed form
  differs from the source anyway.
- Replacing `managed` by the hash table: simpler, but a manifest written
  by 0.7.0 would no longer be readable by an older installer.

## Consequences

- The check trusts the manifest. Someone who edits an owned file and its
  hash in the manifest together passes the check; history and review of
  `.lintel/` changes are the remaining safeguard, and `install.py --check`
  still catches it from a checkout.
- Projects installed before 0.7.0 must run the installer once before
  `check.py` can pass.
- `check.py` cannot say whether the files are out of date with Lintel; only
  the installer, which knows the newer version, can.
