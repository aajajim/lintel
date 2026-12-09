"""Verify that the files Lintel owns in this project are intact.

Usage, from anywhere:
    python .lintel/tools/check.py [project]

The project defaults to the folder that contains `.lintel/`. The check
reads `.lintel/manifest.json`, which lists every file the framework owns,
including the workflows and agents it placed in the tool folders, with the
sha256 of each. It prints one line per owned file that is missing or was
changed by hand. Files the project owns are never looked at.

It needs Python 3.10 or later and nothing else: no Lintel checkout, no
network, no dependency. Use it in the project's check command and in CI.
To also find out whether the files are out of date against a newer Lintel,
run `python <lintel>/scripts/install.py <project> --check` from a checkout.

Exit codes: 0 intact; 1 problems found; 2 nothing could be checked (no
manifest, or a manifest written before content hashes were recorded).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path, PurePosixPath

MANIFEST = PurePosixPath(".lintel/manifest.json")


class CheckError(Exception):
    """The check cannot run; reported in one line without a traceback."""


def content_hash(data: bytes) -> str:
    """sha256 of a file's content, with Windows line endings read as LF.

    A checkout that converts line endings must not look like a hand edit.
    """
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def compare(project: Path, expected: dict[str, str], changed: str = "modified") -> list[str]:
    """One line per file of `expected` (path -> hash) that is missing or differs."""
    problems: list[str] = []
    for rel in sorted(expected):
        target = project / rel
        if not target.is_file():
            problems.append(f"missing: {rel}")
        elif content_hash(target.read_bytes()) != expected[rel]:
            problems.append(f"{changed}: {rel}")
    return problems


def recorded_hashes(manifest: dict) -> dict[str, str]:
    """The owned files and their hashes, as the manifest records them."""
    managed = manifest.get("managed")
    hashes = manifest.get("sha256")
    if not isinstance(managed, list) or not isinstance(hashes, dict) or any(
        rel not in hashes for rel in managed
    ):
        version = manifest.get("framework_version", "an older version")
        raise CheckError(
            f"{MANIFEST} records no content hash for the framework's files "
            f"(it was written by Lintel {version}). Update the project once with "
            "the installer: python <lintel>/scripts/install.py <project>"
        )
    for rel in managed:
        path = PurePosixPath(rel)
        if not isinstance(rel, str) or path.is_absolute() or ".." in path.parts:
            raise CheckError(f"{MANIFEST} lists a path outside the project: {rel}")
    return {rel: hashes[rel] for rel in managed}


def check(project: Path) -> list[str]:
    """Problems with the framework's files in `project`; empty if intact."""
    manifest_path = project / MANIFEST
    if not manifest_path.is_file():
        raise CheckError(f"{project} has no {MANIFEST}; Lintel is not installed there")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise CheckError(f"{manifest_path}: not valid JSON ({exc})") from exc
    if not isinstance(manifest, dict):
        raise CheckError(f"{manifest_path}: not a Lintel manifest")
    return compare(project, recorded_hashes(manifest))


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1 or (args and args[0].startswith("-")):
        print("usage: python .lintel/tools/check.py [project]", file=sys.stderr)
        return 2
    project = Path(args[0]) if args else Path(__file__).resolve().parents[2]
    try:
        problems = check(project.resolve())
    except CheckError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    if problems:
        print(
            f"{len(problems)} problem(s) in files Lintel owns. Do not edit them by hand; "
            "restore them with the installer.",
            file=sys.stderr,
        )
        return 1
    print("Lintel files are intact.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
