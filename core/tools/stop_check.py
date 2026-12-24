"""Refuse to let an agent finish while its uncommitted code fails the check.

A coding tool that can run a command when an agent is about to end its turn
calls this; the installer writes that setting for each tool that has one,
and `.lintel/tool-settings/` shows what it wrote. It can also be run by hand:

    python .lintel/tools/stop_check.py [project]

It does nothing, and exits 0, when:
- the project is not a git repository;
- nothing is uncommitted outside documents (`docs/`, Markdown files,
  `.lintel/`, `status.html`): a session that only planned or reviewed is
  not held back, and committed work has already passed the pre-commit hook;
- `AGENTS.md` does not yet name the check command (`TODO`).

Otherwise it runs the command `AGENTS.md` gives on its line
"Check, no network needed", and exits 2 with the end of its output on
stderr when it fails. Exit 2 is what tells the tool to send the agent back
to work with that output as the reason.

It ignores whatever the tool sends on standard input, and never waits for
it. It needs Python 3.10 or later and git. It changes nothing.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

TIMEOUT = 900
KEPT_LINES = 40


def changed_code(project: Path) -> list[str] | None:
    """Uncommitted paths that are not documents; None when git cannot say.

    Args:
        project: The project's root folder.

    Returns:
        Paths relative to the project; empty when only documents changed.
    """
    try:
        result = subprocess.run(["git", "-C", str(project), "status", "--porcelain", "--untracked-files=all"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    paths = []
    for line in result.stdout.splitlines():
        path = line[3:].split(" -> ")[-1].strip().strip('"')
        if path.startswith(("docs/", ".lintel/")) or path.endswith(".md") or path == "status.html":
            continue
        paths.append(path)
    return paths


def check_command(project: Path) -> str | None:
    """The offline check command as AGENTS.md states it, or None if not yet written.

    Args:
        project: The project's root folder.

    Returns:
        The command as written between backticks.
    """
    try:
        text = (project / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    match = re.search(r"(?mi)^\s*[-*]\s*Check, no network needed[^`\n]*`([^`\n]+)`", text)
    if not match or match.group(1).strip().upper() == "TODO":
        return None
    return match.group(1).strip()


def main(argv: list[str] | None = None) -> int:
    """Run the end-of-turn check from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 nothing to check or the check passes, 2 the check fails or cannot run, with the reason on standard error.
    """
    args = sys.argv[1:] if argv is None else argv
    project = (Path(args[0]) if args else Path(__file__).resolve().parents[2]).resolve()
    changed = changed_code(project)
    command = check_command(project)
    if not changed or command is None:
        return 0
    try:
        result = subprocess.run(command, shell=True, cwd=project, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        print(f"The check command did not finish in {TIMEOUT} seconds: {command}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"The check command could not be started ({exc}): {command}", file=sys.stderr)
        return 2
    if result.returncode == 0:
        return 0
    tail = (result.stdout + result.stderr).strip().splitlines()[-KEPT_LINES:]
    print(f"Uncommitted changes fail the check ({command}). Fix them before finishing, "
          "or say what blocks you.\n" + "\n".join(tail), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
