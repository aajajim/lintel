"""Verify that the files Lintel owns in this project are intact.

Usage, from anywhere:
    python .lintel/tools/check.py [project]

The project defaults to the folder that contains `.lintel/`. The check
reads `.lintel/manifest.json`, which lists every file the framework owns,
including the workflows and agents it placed in the tool folders, with the
sha256 of each. It prints one line per owned file that is missing or was
changed by hand. Files the project owns are never looked at, with one
exception: the settings files of the coding tools, which the manifest
names. Those are the project's to extend,
but the manifest lists the rules Lintel needs in them, such as "edits to
`.lintel/` are refused", and the check reports each one that is missing.
`.lintel/tool-settings/` holds a copy of what Lintel wrote, to merge from.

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

    Args:
        data: The file's bytes.

    Returns:
        The hash as lower-case hexadecimal.
    """
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def compare(project: Path, expected: dict[str, str], changed: str = "modified") -> list[str]:
    """One line per file of `expected` (path -> hash) that is missing or differs.

    Args:
        project: The project's root folder.
        expected: Path relative to the project, to the hash its content must have.
        changed: The word used in the message for a file that differs.

    Returns:
        One message per missing or differing file; empty when all match.
    """
    problems: list[str] = []
    for rel in sorted(expected):
        target = project / rel
        if not target.is_file():
            problems.append(f"missing: {rel}")
        elif content_hash(target.read_bytes()) != expected[rel]:
            problems.append(f"{changed}: {rel}")
    return problems


def recorded_hashes(manifest: dict) -> dict[str, str]:
    """The owned files and their hashes, as the manifest records them.

    Args:
        manifest: The content of `.lintel/manifest.json`.

    Returns:
        Path relative to the project, to recorded hash, for every file Lintel owns.

    Raises:
        CheckError: The manifest records no hashes, or lists a path outside the project.
    """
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


def strip_jsonc(text: str) -> str:
    """JSON with comments and trailing commas (JSONC) turned into plain JSON.

    Args:
        text: The JSONC source.

    Returns:
        The same document as plain JSON; text inside strings is left as it is.
    """
    out, i, quoted = [], 0, False
    while i < len(text):
        ch = text[i]
        if quoted:
            out.append(ch)
            if ch == "\\" and i + 1 < len(text):
                out.append(text[i + 1])
                i += 1
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
            out.append(ch)
        elif text.startswith("//", i):
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = len(text) if end < 0 else end + 2
            continue
        else:
            out.append(ch)
        i += 1
    plain = "".join(out)
    result, quoted, i = [], False, 0
    while i < len(plain):
        ch = plain[i]
        if quoted:
            result.append(ch)
            if ch == "\\" and i + 1 < len(plain):
                result.append(plain[i + 1])
                i += 1
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
            result.append(ch)
        elif ch == "," and plain[i + 1:].lstrip()[:1] in ("}", "]"):
            pass
        else:
            result.append(ch)
        i += 1
    return "".join(result)


def settings_problems(project: Path, required: object) -> list[str]:
    """One line per rule Lintel needs in a tool's settings file and does not find there.

    `required` maps a settings file to {"reference": path, "rules": [...]}; each rule has
    "at" (keys leading to a value), one of "has" (a list holds it), "is" (it equals) or
    "mentions" (its text contains), and "say" (what the rule is, in words).

    Args:
        project: The project's root folder.
        required: The manifest's `required_settings` value; anything that is not a mapping means no rule.

    Returns:
        One message per missing rule or unreadable settings file; empty when every rule is present.
    """
    problems: list[str] = []
    if not isinstance(required, dict):
        return problems
    for rel, spec in sorted(required.items()):
        rules = spec.get("rules", []) if isinstance(spec, dict) else []
        hint = f" (merge from {spec.get('reference')})" if isinstance(spec, dict) and spec.get("reference") else ""
        target = project / rel
        if not target.is_file():
            problems.append(f"missing: {rel}, the tool settings that enforce Lintel's rules{hint}")
            continue
        try:
            data = json.loads(strip_jsonc(target.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            problems.append(f"{rel}: cannot be read as JSON ({exc})")
            continue
        for rule in rules:
            node: object = data
            for key in rule.get("at", []):
                node = node.get(key) if isinstance(node, dict) else None
            if "has" in rule:
                found = isinstance(node, list) and rule["has"] in node
            elif "is" in rule:
                found = node == rule["is"]
            else:
                found = rule.get("mentions", "\0") in json.dumps(node if node is not None else "")
            if not found:
                problems.append(f"{rel}: rule missing: {rule.get('say', rule)}{hint}")
    return problems


def check(project: Path) -> list[str]:
    """Problems with the framework's files in `project`; empty if intact.

    Args:
        project: The project's root folder.

    Returns:
        One message per changed or missing framework file and per missing settings rule.

    Raises:
        CheckError: The project has no manifest, or the manifest is not valid.
    """
    manifest_path = project / MANIFEST
    if not manifest_path.is_file():
        raise CheckError(f"{project} has no {MANIFEST}; Lintel is not installed there")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise CheckError(f"{manifest_path}: not valid JSON ({exc})") from exc
    if not isinstance(manifest, dict):
        raise CheckError(f"{manifest_path}: not a Lintel manifest")
    return compare(project, recorded_hashes(manifest)) + settings_problems(project, manifest.get("required_settings"))


def main(argv: list[str] | None = None) -> int:
    """Run the integrity check from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 intact, 1 at least one problem, 2 the check could not run.
    """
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
            f"{len(problems)} problem(s). Do not edit by hand the files Lintel owns; restore "
            "them with the installer. A rule missing from a tool's settings file is merged "
            "back from `.lintel/tool-settings/`.",
            file=sys.stderr,
        )
        return 1
    print("Lintel files are intact.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
