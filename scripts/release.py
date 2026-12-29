#!/usr/bin/env python3
"""Verify that this checkout can be released, and extract its release notes.

The version is `FRAMEWORK_VERSION` in `scripts/install.py`. The README's
status line and a dated section of `CHANGELOG.md` must agree with it, and so
must the tag when one is given. Nothing is tagged or published here.

    python scripts/release.py                          verify, and print the tag to push
    python scripts/release.py --tag v1.2.3             also verify that tag
    python scripts/release.py --tag v1.2.3 --notes F   also write the notes to F
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def inspect(root: Path, tag: str | None = None) -> tuple[str, str, list[str]]:
    """Read the version and its notes, and list what prevents a release.

    Args:
        root: The Lintel checkout.
        tag: The tag being released, or None to skip that comparison.

    Returns:
        The version, its changelog section without the heading, and one line
        per problem; no problem means the checkout can be released.
    """
    source = (root / "scripts" / "install.py").read_text(encoding="utf-8")
    found = re.search(r'(?m)^FRAMEWORK_VERSION = "(\d+\.\d+\.\d+)"$', source)
    if not found:
        return "", "", ["scripts/install.py: no FRAMEWORK_VERSION of the form X.Y.Z"]
    version = found.group(1)
    problems = []
    if tag is not None and tag != f"v{version}":
        problems.append(f"tag {tag} does not match version {version}: expected v{version}")
    if f"Status: version {version}," not in (root / "README.md").read_text(encoding="utf-8"):
        problems.append(f"README.md: the status line does not say version {version}")
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    section = re.search(
        rf"(?ms)^## {re.escape(version)} \(\d{{4}}-\d{{2}}-\d{{2}}\)\n(.*?)(?=^## |\Z)", changelog)
    notes = section.group(1).strip() if section else ""
    if not notes:
        problems.append(f"CHANGELOG.md: no dated section with notes for {version}")
    return version, notes, problems


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: The arguments, or None to read them from the command line.

    Returns:
        0 when the checkout can be released, 1 otherwise.
    """
    parser = argparse.ArgumentParser(description="Verify that this checkout of Lintel can be released.")
    parser.add_argument("--tag", help="the tag being released, for example v1.2.3")
    parser.add_argument("--notes", type=Path, help="write the release notes to this file")
    args = parser.parse_args(argv)
    version, notes, problems = inspect(ROOT, args.tag)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    if args.notes:
        args.notes.write_text(notes + "\n", encoding="utf-8")
    print(f"ready to release as v{version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
