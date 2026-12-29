"""Save a change to an optional part of a starter, from a project that has the part.

Usage:
    python scripts/new_project.py <folder>/starter-app --starter <name> --with storage/s3
    (change the project and run its checks)
    python scripts/starter_part.py <folder>/starter-app --starter <name> --part storage/s3

A part lives in `starters/<name>/with/<slot>-<profile>/`: `files/` holds what it adds,
`changes.patch` what it changes in the starter's own files. This writes both again
from the difference between the project and a new one without the part. The project
is called `starter-app`, so that the starter's placeholder is where it belongs.
Files that git ignores, and those that Lintel installs, are left out.

Exit codes: 0 saved; 2 the request cannot be carried out.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import install
import new_project

# What a starter brings at the top of a project; the rest comes from Lintel.
OWN = ("backend", "deploy", "docs", "frontend", "tools", "Dockerfile", "Jenkinsfile", "README.md", "ruff.toml")


def git(folder: Path, *command: str) -> bytes:
    """Run git in a folder.

    Args:
        folder: The folder.
        *command: The arguments.

    Returns:
        What it printed, as it is.
    """
    return subprocess.run(["git", "-C", str(folder), *command], capture_output=True, check=True).stdout


def save(project: Path, starter: Path, part: str) -> None:
    """Write a part again from a project.

    Args:
        project: The project, created with the part.
        starter: The starter's folder.
        part: The profile the part comes with.

    Raises:
        InstallError: The project has another name, or a new one could not be created.
    """
    if project.name != new_project.PLACEHOLDER:
        raise install.InstallError(f"the project must be called {new_project.PLACEHOLDER}")
    with tempfile.TemporaryDirectory() as folder:
        plain = Path(folder) / new_project.PLACEHOLDER
        new_project.create(plain, starter, None)
        git(plain, "add", "--all")
        for name in git(plain, "ls-files", "-z", "--", *OWN).decode().split("\0")[:-1]:
            (plain / name).unlink()
        kept = git(project, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *OWN)
        for name in set(kept.decode().split("\0")[:-1]):
            if (project / name).is_file():
                (plain / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(project / name, plain / name)
        # The first `add` is what the difference is taken from.
        before = git(plain, "write-tree").decode().strip()
        git(plain, "add", "--all")
        difference = ["diff", "--cached", "--no-renames", "--no-color", "--no-ext-diff", before]
        added = git(plain, *difference, "--name-only", "--diff-filter=A", "-z").decode().split("\0")[:-1]
        target = new_project.part_folder(starter, part)
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir(parents=True)
        (target / "changes.patch").write_bytes(git(plain, *difference, "--diff-filter=a"))
        for name in added:
            (target / "files" / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(plain / name, target / "files" / name)


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Save a change to an optional part of a starter.")
    parser.add_argument("project", type=Path, help="a project created with the part")
    parser.add_argument("--starter", required=True, help="which starter")
    parser.add_argument("--part", required=True, help="the profile it comes with, such as storage/s3")
    args = parser.parse_args(argv)
    try:
        save(args.project.resolve(), new_project.STARTERS / args.starter, args.part)
    except install.InstallError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("Saved. See the difference with git, then run python tests/test_starter.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
