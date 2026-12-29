"""Create a project from a starter: a working application with its pipeline.

Usage:
    python scripts/new_project.py <folder> [--starter <name>] [--tools claude,kilo]
    python scripts/new_project.py --list

A starter is a folder under `starters/`: `starter.json` names the profiles it
is built for, the commands for `AGENTS.md`, and under `fits` the answers to
`start.py` it suits; `project/` holds the files. Under `from` it may take some of
another starter's files, by path, so that two starters do not hold the same code
twice; its own files win. They are copied once and belong to the project from then on. The project takes the
folder's name. Lintel is then installed with those profiles, and a git
repository is created with its hooks on, and nothing committed.

Exit codes: 0 created; 2 the request cannot be carried out.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import install

STARTERS = install.ROOT / "starters"
DEFAULT = "python-fastapi-postgresql"
PLACEHOLDER = "starter-app"
# Left by running a starter's own tools in place; never part of a project.
LEFTOVERS = shutil.ignore_patterns(".venv", "__pycache__", ".*_cache", ".hypothesis", "mutants", "var", ".env",
                                   "releases.json", "node_modules", "dist", ".angular")


def create(project: Path, starter: Path, tools: str | None, options: list[str] | None = None) -> None:
    """Create the project.

    Args:
        project: The folder to create; it may exist if it is empty.
        starter: The starter's folder.
        tools: The coding tools to install Lintel for, comma-separated; None for the default.
        options: Arguments for `install.py` in place of the starter's own profiles and `tools`.

    Raises:
        InstallError: The folder is not empty, its name cannot name a project, there is no such
            starter, or Lintel could not be installed.
    """
    if not (starter / "starter.json").is_file():
        raise install.InstallError(f"no starter named '{starter.name}'; run with --list to see the choices")
    if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", project.name):
        raise install.InstallError(f"'{project.name}' cannot name a project: use lower case, digits and hyphens")
    if project.exists() and (not project.is_dir() or any(project.iterdir())):
        raise install.InstallError(f"{project} exists and is not an empty folder")
    about = json.loads((starter / "starter.json").read_text(encoding="utf-8"))

    shared = about.get("from", {"starter": "", "take": []})
    for name in shared["take"]:
        source, target = STARTERS / shared["starter"] / "project" / name, project / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target, ignore=LEFTOVERS, dirs_exist_ok=True)
        else:
            shutil.copy2(source, target)
    shutil.copytree(starter / "project", project, ignore=LEFTOVERS, dirs_exist_ok=True)
    for path in project.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            if PLACEHOLDER in text:
                path.write_text(text.replace(PLACEHOLDER, project.name), encoding="utf-8", newline="\n")
    agents = (install.CORE / "templates" / "AGENTS.md").read_text(encoding="utf-8")
    for label, command in about["commands"].items():
        agents = agents.replace(f"- {label}: `TODO`", f"- {label}: `{command}`")
    (project / "AGENTS.md").write_text(agents, encoding="utf-8", newline="\n")

    if options is None:
        options = ["--profiles", ",".join(about["profiles"]), *(["--tools", tools] if tools else [])]
    if install.main([str(project), *options]) != 0:
        raise install.InstallError("Lintel could not be installed")
    for command in (["init", "--quiet", "--initial-branch", "main"], ["config", "core.hooksPath", ".githooks"]):
        subprocess.run(["git", "-C", str(project), *command], check=True)


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Create a project from a starter.")
    parser.add_argument("project", type=Path, nargs="?", help="the folder to create")
    parser.add_argument("--starter", default=DEFAULT, help=f"which starter (default: {DEFAULT})")
    parser.add_argument("--tools", help="coding tools, as for install.py")
    parser.add_argument("--list", action="store_true", help="list the starters and exit")
    args = parser.parse_args(argv)
    if args.list:
        for about in sorted(STARTERS.glob("*/starter.json")):
            print(f"{about.parent.name}  {json.loads(about.read_text(encoding='utf-8'))['summary']}")
        return 0
    if args.project is None:
        print("error: give the folder to create, or --list", file=sys.stderr)
        return 2
    try:
        create(args.project.resolve(), STARTERS / args.starter, args.tools)
    except install.InstallError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\nCreated. Its README.md says how to check and run it. "
          "Next: /frame, /domain and /spec, then /skeleton to finish what the starter leaves open.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
