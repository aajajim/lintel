"""Merge the pull request CI has just passed, if `approval.py` accepts it.

Usage, in GitHub Actions, from a checkout of main with every branch:
    python3 tools/light_merge.py

It finds the open pull request of the branch `BRANCH` at the commit `SHA`, puts
that commit in a folder of its own, and has main's copy of
`.lintel/tools/approval.py` judge it. Nothing of the change is run. If it is
accepted, it is merged at that very commit, and CI is started on main, which
deploys it: GitHub starts nothing by itself after a merge made by a workflow.

It reads `GITHUB_REPOSITORY`, `GH_TOKEN`, `BRANCH` and `SHA`, and needs git and
`gh`. A rule on main that asks for a person's review still holds: GitHub then
refuses the merge.

Exit codes: 0 merged, or left to a person, with the reasons; 1 a command failed.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def call(path: str, *args: str) -> Any:  # noqa: ANN401
    """Call the GitHub API on this repository.

    Args:
        path: What follows the repository in the address.
        *args: More arguments for `gh api`.

    Returns:
        GitHub's answer, read from JSON; None when it is empty.
    """
    address = f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    done = subprocess.run(
        ["gh", "api", address, *args], check=True, stdout=subprocess.PIPE, text=True
    )
    return json.loads(done.stdout) if done.stdout.strip() else None


def judge(sha: str) -> tuple[bool, str]:
    """Have main's copy of the script judge a commit.

    Args:
        sha: The commit.

    Returns:
        Whether the pipeline may merge it, and what the script printed.
    """
    with tempfile.TemporaryDirectory() as folder:
        change = Path(folder) / "change"
        subprocess.run(
            ["git", "worktree", "add", "--quiet", "--detach", str(change), sha],
            cwd=ROOT,
            check=True,
        )
        script = ROOT / ".lintel" / "tools" / "approval.py"
        done = subprocess.run(
            [sys.executable, "-I", str(script), str(change), "--base", "origin/main"],
            stdout=subprocess.PIPE,
            text=True,
        )
        subprocess.run(["git", "worktree", "remove", "--force", str(change)], cwd=ROOT, check=True)
    return done.returncode == 0, done.stdout


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    sha, owner = os.environ["SHA"], os.environ["GITHUB_REPOSITORY"].split("/")[0]
    head = f"head={owner}:{os.environ['BRANCH']}"
    try:
        found = call(
            "pulls",
            "--method",
            "GET",
            "-f",
            "state=open",
            "-f",
            "base=main",
            "-f",
            head,
        )
        pull = next((p for p in found if p["head"]["sha"] == sha and not p["draft"]), None)
        if pull is None:
            print("No open pull request to main is at this commit.")
            return 0
        accepted, said = judge(sha)
        print(said)
        if not accepted:
            return 0
        title = f"commit_title={pull['title']} (#{pull['number']})"
        message = "commit_message=Merged by the pipeline.\n\nLight-approval: yes"
        merge = f"pulls/{pull['number']}/merge"
        call(merge, "--method", "PUT", "-f", f"sha={sha}", "-f", title, "-f", message)
        call("actions/workflows/ci.yml/dispatches", "--method", "POST", "-f", "ref=main")
        print(f"Merged #{pull['number']}. Read it when you can.")
    except subprocess.CalledProcessError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
