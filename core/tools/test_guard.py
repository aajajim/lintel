"""Fail when a change weakens the tests without saying so.

Usage, from anywhere:
    python .lintel/tools/test_guard.py [project] [--base REF]

It compares the working tree with a base commit: `--base`, or else the
point where the current branch left the main branch (`origin/main`, `main`,
`origin/master`, `master`, whichever exists first), or the last commit when
already on it. In the test files of that difference it reports:

- a test file deleted;
- a test removed (its name no longer appears);
- a marker added that skips a test or runs only some: skip, xfail, only,
  todo, disabled, ignore;
- more assertions removed from a file than added to it.

It also lists, without failing, mocks added for the project's own code: a
test that replaces the thing it is meant to prove needs a reviewer's eye.

A removal that is intended is declared in `docs/test-changes.md`, in the
same change: one table row whose first cell is the test file's path in
backticks, with the reason. Declared findings are printed and do not fail.

It reads; it changes nothing. It needs Python 3.10 or later and git.

Exit codes: 0 nothing undeclared, or git cannot tell (said in the output);
1 at least one undeclared finding.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path, PurePosixPath

DECLARATIONS = "docs/test-changes.md"
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|specs?|e2e)/|(^|/)test_[^/]+\.py$|_test\.(py|go)$"
    r"|\.(test|spec)\.[cm]?[jt]sx?$|Tests?\.(java|kt|cs)$"
)
TEST_NAME = re.compile(
    r"^\s*(?:async\s+)?def\s+(test\w*)"                       # Python
    r"|^\s*(?:it|test)(?:\.\w+)?\s*\(\s*([\"'`])(.+?)\2"      # JavaScript, TypeScript
    r"|^\s*func\s+(Test\w+)"                                 # Go
    r"|^\s*(?:public\s+|internal\s+)?(?:void|fun)\s+(\w+)\s*\("  # Java, Kotlin, C#
)
SKIP = re.compile(
    r"pytest\.mark\.(skip|skipif|xfail)|pytest\.skip\(|unittest\.skip|"
    r"\b(it|test|describe)\.(skip|only|todo)\s*\(|\b(xit|xdescribe|xtest|fit|fdescribe)\s*\(|"
    r"\bt\.Skip(f|Now)?\(|@Disabled\b|@Ignore\b"
)
ASSERTION = re.compile(r"\bassert\b|\bexpect\s*\(|\.assert\w*\(|\bassert\w+\(|\.should\b|\brequire\.\w+\(")
OWN_MOCK = re.compile(r"\bpatch(?:\.object)?\(\s*[\"']([\w.]+)|\bjest\.mock\(\s*[\"'](\.{1,2}/[^\"']+|@/[^\"']+)|\bvi\.mock\(\s*[\"'](\.{1,2}/[^\"']+|@/[^\"']+)")


def git(project: Path, *args: str) -> str | None:
    """Run a git command in the project.

    Args:
        project: The project's root folder.
        *args: The git arguments.

    Returns:
        What git printed, or None when git is missing or the command failed.
    """
    try:
        result = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def find_base(project: Path, asked: str | None) -> str | None:
    """The commit to compare with, or None when git cannot name one.

    Args:
        project: The project's root folder.
        asked: A commit, branch or tag given by the caller, if any.

    Returns:
        The reference asked for; else the point where the branch left the main branch; else the
        last commit.
    """
    if asked:
        return asked if git(project, "rev-parse", "--verify", "--quiet", asked) else None
    head = (git(project, "rev-parse", "--verify", "--quiet", "HEAD") or "").strip()
    if not head:
        return None
    for main in ("origin/main", "main", "origin/master", "master"):
        base = (git(project, "merge-base", "HEAD", main) or "").strip()
        if base:
            return base
    return head


def read_diff(project: Path, base: str) -> dict[str, dict]:
    """Per changed file: whether it was deleted, and its added and removed lines.

    Args:
        project: The project's root folder.
        base: The commit to compare the working tree with.

    Returns:
        Path to `deleted`, `added` and `removed`, for tracked and untracked files alike.
    """
    files: dict[str, dict] = {}
    names = git(project, "diff", "--name-status", "--no-renames", base) or ""
    for line in names.splitlines():
        status, _, path = line.partition("\t")
        files[path] = {"deleted": status.startswith("D"), "added": [], "removed": []}
    current = None
    for line in (git(project, "diff", "--unified=0", "--no-renames", "--no-color", base) or "").splitlines():
        if line.startswith("diff --git "):
            current = None
        elif line.startswith("+++ b/"):
            current = files.get(line[6:])
        elif line.startswith("--- a/"):
            current = current or files.get(line[6:])
        elif current is not None and line.startswith("+") and not line.startswith("+++"):
            current["added"].append(line[1:])
        elif current is not None and line.startswith("-") and not line.startswith("---"):
            current["removed"].append(line[1:])
    return files


def names_in(lines: list[str]) -> set[str]:
    """Find the tests that a set of lines defines.

    Args:
        lines: Source lines, as added or removed by a change.

    Returns:
        The test names found, in any of the languages the guard knows.
    """
    found = set()
    for line in lines:
        match = TEST_NAME.search(line)
        if match:
            found.add(next(g for g in (match.group(1), match.group(3), match.group(4), match.group(5)) if g))
    return found


def own_roots(project: Path) -> set[str]:
    """Names of the project's own top-level packages, for telling a mock of own code from one of a library.

    Args:
        project: The project's root folder.

    Returns:
        The package names.
    """
    roots = set()
    for depth in ("*", "*/*", "*/*/*"):
        for init in project.glob(f"{depth}/__init__.py"):
            if not any(part.startswith(".") or part in ("node_modules", "venv") for part in init.parts):
                roots.add(init.parent.name)
    return roots


def examine(project: Path, base: str) -> tuple[list[tuple[str, str]], list[str], set[str]]:
    """Findings as (file, what), notes, and the files declared in this change.

    Args:
        project: The project's root folder.
        base: The commit to compare the working tree with.

    Returns:
        The findings that fail the guard unless declared, the notes that never fail it, and the
        test files given a row in `docs/test-changes.md` by this same change.
    """
    files = read_diff(project, base)
    declared = set()
    for line in files.get(DECLARATIONS, {}).get("added", []):
        cell = re.match(r"\s*\|\s*`([^`]+)`", line)
        if cell:
            declared.add(PurePosixPath(cell.group(1).strip()).as_posix())
    roots = own_roots(project)
    findings: list[tuple[str, str]] = []
    notes: list[str] = []
    for path, change in sorted(files.items()):
        if not TEST_PATH.search(path):
            continue
        if change["deleted"]:
            findings.append((path, "test file deleted"))
            continue
        for name in sorted(names_in(change["removed"]) - names_in(change["added"])):
            findings.append((path, f"test removed: {name}"))
        for line in change["added"]:
            marker = SKIP.search(line)
            if marker:
                findings.append((path, f"marker added: {marker.group(0).strip()}"))
            mock = OWN_MOCK.search(line)
            if mock:
                target = next(g for g in mock.groups() if g)
                if target.startswith((".", "@/")) or target.split(".")[0] in roots:
                    notes.append(f"{path}: mock of the project's own code added: {target}")
        removed = sum(1 for line in change["removed"] if ASSERTION.search(line))
        added = sum(1 for line in change["added"] if ASSERTION.search(line))
        if removed > added:
            findings.append((path, f"{removed} assertion(s) removed, {added} added"))
    return findings, notes, declared


def main(argv: list[str] | None = None) -> int:
    """Run the test guard from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 nothing undeclared or git cannot tell, 1 at least one undeclared weakening.
    """
    parser = argparse.ArgumentParser(description="Fail when a change weakens the tests without saying so.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--base", help="commit, branch or tag to compare the working tree with")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    base = find_base(project, args.base)
    if base is None:
        print("Tests not compared: no git history to compare with" + (f" at {args.base}" if args.base else "") + ".")
        return 0
    findings, notes, declared = examine(project, base)
    open_findings = [(path, what) for path, what in findings if path not in declared]
    for path, what in findings:
        print(f"  {path}: {what}" + ("  (declared)" if path in declared else ""))
    for note in notes:
        print(f"  to review: {note}")
    if open_findings:
        print(f"{len(open_findings)} test change(s) not declared. If intended, add a row to {DECLARATIONS} "
              "in this change: the file's path in backticks and the reason. If not, restore the tests.")
        return 1
    print("Tests were not weakened." if not findings else "Every test change is declared.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
