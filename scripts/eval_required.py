"""Ask for an evaluation when a pull request changes what agents are told to do.

    PR_BODY="$(cat description.md)" python scripts/eval_required.py <base>

`<base>` is the commit the change starts from. When the change touches a
workflow or an agent (`core/workflows/`, `core/agents/`), it needs one of:

- a result under `evals/results/` in the same change; or
- a line `No evaluation: <reason>` in the description, read from `PR_BODY`.

It cannot judge the result or the reason; the person who merges does.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTRUCTIONS = ("core/workflows/", "core/agents/")
SHORTEST_REASON = 15


def missing_evaluation(changed: list[str], description: str) -> str:
    """Say what is missing, if anything.

    Args:
        changed: The paths the change touches.
        description: The text of the pull request.

    Returns:
        A message, or an empty string when nothing is missing.
    """
    instructions = sorted(path for path in changed if path.startswith(INSTRUCTIONS))
    if not instructions or any(re.fullmatch(r"evals/results/[^/]+\.md", path) for path in changed):
        return ""
    visible = re.sub(r"(?s)<!--.*?-->", "", description)
    reason = re.search(r"(?im)^[-*\s]*No evaluation:[ \t]*(.+?)\s*$", visible)
    if reason and len(reason.group(1)) >= SHORTEST_REASON:
        return ""
    return ("Instructions for agents changed without an evaluation:\n"
            + "".join(f"  {path}\n" for path in instructions)
            + "Add a result under evals/results/ (see evals/README.md), or a line\n"
              "`No evaluation: <reason>` to the description of the pull request.")


def main(argv: list[str] | None = None) -> int:
    """Run the check from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 nothing is missing, 1 an evaluation or a reason is, 2 the base is not known.
    """
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python scripts/eval_required.py <base>", file=sys.stderr)
        return 2
    diff = subprocess.run(["git", "diff", "--name-only", "--no-renames", f"{args[0]}...HEAD"], cwd=ROOT,
                          capture_output=True, text=True)
    if diff.returncode != 0:
        print(diff.stderr.strip(), file=sys.stderr)
        return 2
    message = missing_evaluation(diff.stdout.splitlines(), os.environ.get("PR_BODY", ""))
    print(message or "No evaluation is missing.")
    return 1 if message else 0


if __name__ == "__main__":
    raise SystemExit(main())
