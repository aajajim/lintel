"""Measure a change the way a reviewer feels it: lines of logic, not lines of text.

Usage, from anywhere:
    python .lintel/tools/change_size.py [project] [--base REF] [--limit N]

It compares the working tree with a base commit (`--base`, or the point
where the branch left the main branch, or the last commit) and counts the
lines added or removed in code files after setting aside what costs little
to review:

- test files, documents, and files git marks as generated;
- blank lines and comment lines;
- Python docstrings.

So documenting code never makes a change "larger", and a file that was only
commented or re-documented counts for nothing. It prints the total, the
files that weigh most, and how much was set aside. With `--limit N` it
exits 1 when the total is over N; without it, it only reports.

A rename or a move still shows as lines of logic: a mechanical change
belongs in a plan of its own, which has no size limit (see the standing
rules in `.lintel/lifecycle.md`).

It needs Python 3.10 or later and git. It changes nothing.

Exit codes: 0 measured (or git cannot tell, said in the output); 1 over the
limit given.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import re
import subprocess
from pathlib import Path

CODE = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".java", ".kt", ".go", ".cs", ".sql", ".css", ".scss",
        ".html", ".vue", ".rs", ".rb", ".php", ".c", ".h", ".cpp", ".sh"}
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|specs?|e2e)/|(^|/)test_[^/]+\.py$|_test\.(py|go)$"
    r"|\.(test|spec)\.[cm]?[jt]sx?$|Tests?\.(java|kt|cs)$"
)
HASH_COMMENTS = {".py", ".sh", ".rb"}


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
    """Choose the commit the working tree is compared with.

    Args:
        project: The project's root folder.
        asked: A commit, branch or tag given by the caller, if any.

    Returns:
        The reference asked for; else the point where the branch left the main branch; else the last
        commit; None when the reference does not exist or there is no history.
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


def logic_lines(text: str, suffix: str) -> list[str]:
    """Keep the lines of a source file that carry logic.

    Args:
        text: The file's content.
        suffix: Its extension in lower case, with the dot; it selects the comment syntax.

    Returns:
        The lines, stripped, without blank lines, comment lines and, for Python, docstrings.
    """
    lines = text.splitlines()
    dropped: set[int] = set()
    if suffix == ".py":
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
                    first = node.body[0]
                    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                        dropped.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
        except SyntaxError:
            pass
    kept, in_block = [], False
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if number in dropped or not stripped:
            continue
        if suffix in HASH_COMMENTS:
            if stripped.startswith("#"):
                continue
        elif suffix == ".sql":
            if stripped.startswith("--"):
                continue
        else:
            if in_block:
                in_block = "*/" not in stripped
                continue
            if stripped.startswith("//"):
                continue
            if stripped.startswith("/*"):
                in_block = "*/" not in stripped
                continue
            if stripped.startswith("*"):
                continue
            if stripped.startswith("<!--") and stripped.endswith("-->"):
                continue
        kept.append(stripped)
    return kept


def measure(project: Path, base: str) -> tuple[list[tuple[str, int]], int]:
    """Weigh every changed file.

    Args:
        project: The project's root folder.
        base: The commit to compare the working tree with.

    Returns:
        The code files with lines of logic added or removed, heaviest first, and the number of changed
        files set aside (tests, documents, generated, or changed in comments only).
    """
    names = git(project, "diff", "--name-only", "--no-renames", base) or ""
    untracked = git(project, "ls-files", "--others", "--exclude-standard") or ""
    weights, aside = [], 0
    for path in sorted(set(names.splitlines()) | set(untracked.splitlines())):
        suffix = Path(path).suffix.lower()
        attrs = git(project, "check-attr", "linguist-generated", "--", path) or ""
        if suffix not in CODE or TEST_PATH.search(path) or attrs.strip().endswith(": true") \
                or path.startswith((".lintel/", "docs/")):
            aside += 1
            continue
        old = git(project, "show", f"{base}:{path}") or ""
        target = project / path
        new = target.read_text(encoding="utf-8", errors="replace") if target.is_file() else ""
        changed = sum(1 for line in difflib.ndiff(logic_lines(old, suffix), logic_lines(new, suffix))
                      if line.startswith(("+ ", "- ")))
        if changed:
            weights.append((path, changed))
        else:
            aside += 1
    return sorted(weights, key=lambda w: -w[1]), aside


def main(argv: list[str] | None = None) -> int:
    """Run the measure from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 measured or not measurable, 1 over the limit given.
    """
    parser = argparse.ArgumentParser(description="Measure a change in lines of logic.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--base", help="commit, branch or tag to compare the working tree with")
    parser.add_argument("--limit", type=int, help="exit 1 when the total is over this number")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    base = find_base(project, args.base)
    if base is None:
        print("Change not measured: no git history to compare with.")
        return 0
    weights, aside = measure(project, base)
    total = sum(w for _, w in weights)
    print(f"{total} line(s) of logic changed in {len(weights)} file(s); "
          f"{aside} changed file(s) set aside (tests, documents, generated, comments or docstrings only).")
    for path, weight in weights[:8]:
        print(f"  {weight:>5}  {path}")
    if args.limit is not None and total > args.limit:
        print(f"Over the limit of {args.limit}. Split the work, or, if this is a mechanical change "
              "(a rename, a move), give it a plan of its own.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
