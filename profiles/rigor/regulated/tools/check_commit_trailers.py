"""Fail when a commit lacks the audit trailers.

Usage:
    python .lintel/tools/check_commit_trailers.py <base-ref> [<head-ref>]

Checks every non-merge commit in <base-ref>..<head-ref> (head defaults to
HEAD). Each must carry a `Workflow:` trailer and either a `Plan:` or a
`Change:` trailer. Exit code 1 if any commit fails.
"""

from __future__ import annotations

import subprocess
import sys

REQUIRED = ("workflow",)
ONE_OF = ("plan", "change")


def trailers(message: str) -> set[str]:
    """Return the lower-cased keys of the trailer block ending a message."""
    lines = message.rstrip().splitlines()
    keys: set[str] = set()
    for line in reversed(lines):
        if not line.strip():
            break
        key, sep, value = line.partition(":")
        if not sep or not value.strip() or " " in key.strip():
            break
        keys.add(key.strip().lower())
    return keys


def problems(message: str) -> list[str]:
    """Return what is missing from one commit message."""
    found = trailers(message)
    missing = [f"{key.capitalize()}:" for key in REQUIRED if key not in found]
    if not any(key in found for key in ONE_OF):
        missing.append("Plan: or Change:")
    return missing


def main(argv: list[str]) -> int:
    if not 1 <= len(argv) <= 2:
        print(__doc__, file=sys.stderr)
        return 2
    base = argv[0]
    head = argv[1] if len(argv) == 2 else "HEAD"
    log = subprocess.run(
        ["git", "log", "--no-merges", "--format=%H%x00%B%x01", f"{base}..{head}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    failed = 0
    for entry in log.split("\x01"):
        if not entry.strip():
            continue
        sha, _, message = entry.strip().partition("\x00")
        missing = problems(message)
        if missing:
            failed += 1
            title = message.strip().splitlines()[0] if message.strip() else ""
            print(f"{sha[:10]} {title}\n    missing: {', '.join(missing)}")
    if failed:
        print(f"\n{failed} commit(s) without the required trailers")
        return 1
    print("all commits carry the required trailers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
