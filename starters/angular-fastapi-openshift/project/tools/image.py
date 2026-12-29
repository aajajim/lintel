"""Build the application's image, scan it, and send it to the registry.

Usage:
    python3 tools/image.py build    build it from the files as they are now
    python3 tools/image.py scan     run the company's scans on it
    python3 tools/image.py push     send it to the registry; prints its full name
    python3 tools/image.py name     print the name it has, or will have

The version is the commit, with `-changed` when a file differs from it. An
image with such a version runs in DEV only. `deploy/company.json` says which
base images, package mirrors, registry and scans to use. Sign in to the
registry yourself first (`podman login`).

Exit codes: 0 done; 1 a command failed or something is not set.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys

from machine import ROOT, company, containers, setting

NAME = "starter-app"


class Refused(Exception):
    """What was asked cannot be done; the message says why, and what to do."""


def version() -> str:
    """Name the version of the files as they are now.

    Returns:
        The commit, with `-changed` when a file differs from it.

    Raises:
        Refused: Nothing is committed yet.
    """
    git = ["git", "-C", str(ROOT)]
    head = [*git, "rev-parse", "--short=12", "HEAD"]
    commit = subprocess.run(head, capture_output=True, text=True, check=False)
    if commit.returncode != 0:
        raise Refused("nothing is committed yet: commit first, so that the image has a version")
    changes = [*git, "status", "--porcelain"]
    changed = subprocess.run(changes, capture_output=True, text=True, check=True).stdout.strip()
    return commit.stdout.strip() + ("-changed" if changed else "")


def local_name(of: str) -> str:
    """Name an image on this machine.

    Args:
        of: Its version.

    Returns:
        The name.
    """
    return f"localhost/{NAME}:{of}"


def registry_name(of: str) -> str:
    """Name an image in the company's registry.

    Args:
        of: Its version.

    Returns:
        The name.

    Raises:
        Refused: No registry is set, or the version is not a commit.
    """
    registry = str(company().get("registry") or "").rstrip("/")
    if not registry:
        raise Refused('set "registry" in deploy/company.json, such as registry.example.com/team')
    if of.endswith("-changed"):
        raise Refused("commit your changes first: only a commit's image leaves this machine")
    return f"{registry}/{NAME}:{of}"


def run(command: list[str]) -> None:
    """Run a command and show what it prints.

    Args:
        command: The command.

    Raises:
        Refused: It failed.
    """
    if subprocess.run(command, cwd=ROOT, check=False).returncode != 0:
        raise Refused(f"this failed: {shlex.join(command)}")


def build() -> str:
    """Build the image of the files as they are now.

    Returns:
        Its version.

    Raises:
        Refused: Nothing is committed yet, or the build failed.
    """
    of = version()
    sources = {
        "NODE_IMAGE": setting("images", "node"),
        "PYTHON_IMAGE": setting("images", "python"),
        "NPM_REGISTRY": setting("packages", "npm"),
        "PYTHON_INDEX": setting("packages", "python"),
        "APP_VERSION": of,
    }
    given = [f"--build-arg={name}={value}" for name, value in sources.items() if value]
    certificates = str(company().get("certificates") or "")
    if certificates:
        path = (ROOT / certificates).resolve()  # a full path stays as it is
        if not path.is_file():
            raise Refused(f'"certificates" in deploy/company.json names {path}: no such file')
        given.append(f"--secret=id=certificates,src={path}")
    run([containers(), "build", *given, "--tag", local_name(of), "."])
    return of


def scan(of: str) -> None:
    """Run each of the company's scans on an image.

    Args:
        of: Its version.

    Raises:
        Refused: A scan failed, or `scan` is not a list of commands.
    """
    commands = company().get("scan")
    if not isinstance(commands, list):
        raise Refused('"scan" in deploy/company.json is a list of commands')
    for command in commands:
        run([part.replace("{image}", local_name(of)) for part in shlex.split(str(command))])
    print(
        f"{len(commands)} scan(s) passed." if commands else "No scan is set; see docs/company.md."
    )


def push(of: str) -> str:
    """Send an image to the registry.

    Args:
        of: Its version.

    Returns:
        Its name there.

    Raises:
        Refused: No registry is set, the version is not a commit, or the registry refused it.
    """
    there = registry_name(of)
    run([containers(), "tag", local_name(of), there])
    run([containers(), "push", there])
    return there


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Build, scan and push the image.")
    parser.add_argument("do", choices=["build", "scan", "push", "name"])
    do = parser.parse_args().do
    try:
        if do == "build":
            print(local_name(build()))
        elif do == "scan":
            scan(version())
        elif do == "push":
            print(push(version()))
        else:
            of = version()
            print(registry_name(of) if company().get("registry") else local_name(of))
    except Refused as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
