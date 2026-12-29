"""Prove a deployment and a rollback on this machine, with the real release script.

Usage:
    python3 tools/rehearse.py <image archive> <version>

In an environment of its own, removed at the end, it:
1. deploys a stand-in for the previous version and stores an item;
2. deploys the version in the archive, the way staging receives it;
3. rolls back, and finds the item still there;
4. deploys a version that cannot start, and sees the one before kept in service.

The stand-in has the same code under another version number: this proves the
release path, not that an older release runs on a newer schema.

Exit codes: 0 every step held; 1 one did not.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
IMAGE = "starter-app"
PREVIOUS, BROKEN = "rehearsal-previous", "rehearsal-broken"


def docker(*args: str, text: str | None = None) -> None:
    """Run a Docker command that must succeed.

    Args:
        *args: The arguments of Docker.
        text: What to send on standard input.
    """
    subprocess.run(["docker", *args], input=text, text=True, check=True)


def expect(what: str, holds: bool) -> None:
    """State what was observed, and stop when it is not what was expected.

    Args:
        what: The expectation, in words.
        holds: Whether it was observed.

    Raises:
        SystemExit: It was not.
    """
    print(f"{'ok    ' if holds else 'FAILED'} {what}", flush=True)
    if not holds:
        raise SystemExit(1)


class Environment:
    """A deployment in a temporary folder, on a free port.

    Attributes:
        home: The folder, a copy of `deploy/`.
        port: The port the application is published on.
    """

    def __init__(self, home: Path) -> None:
        """Copy the release files.

        Args:
            home: A folder that does not exist yet.
        """
        self.home = home
        shutil.copytree(
            ROOT / "deploy",
            home,
            ignore=shutil.ignore_patterns(".env", "releases.json", "__pycache__"),
        )
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            self.port = str(free.getsockname()[1])
        self._variables = os.environ | {
            "COMPOSE_PROJECT": f"rehearsal-{os.getpid()}",
            "PORT": self.port,
            "RELEASE_WAIT_SECONDS": "20",
        }

    def release(self, *args: str) -> bool:
        """Run the release script.

        Args:
            *args: Its arguments.

        Returns:
            True when it succeeded.
        """
        command = [sys.executable, str(self.home / "release.py"), *args]
        return subprocess.run(command, env=self._variables, check=False).returncode == 0

    def version(self) -> str:
        """Ask the application which version it is.

        Returns:
            The version it answers with.
        """
        return str(self._ask("/health")["version"])

    def items(self) -> list[str]:
        """List the names of the stored items.

        Returns:
            The names, oldest first.
        """
        return [item["name"] for item in self._ask("/items")]

    def add_item(self, name: str) -> None:
        """Store an item.

        Args:
            name: Its name.
        """
        self._ask("/items", {"name": name})

    def remove(self) -> None:
        """Delete the containers and the data."""
        compose = ["docker", "compose", "--project-directory", str(self.home)]
        variables = self._variables | {"APP_IMAGE": "none"}
        subprocess.run([*compose, "down", "--volumes"], env=variables, check=False)

    def _ask(self, path: str, body: dict[str, str] | None = None) -> Any:  # noqa: ANN401
        text = (self.home / ".env").read_text(encoding="utf-8")
        token = re.findall(r"(?m)^API_TOKEN=(\w+)$", text)[0]
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(body).encode() if body else None,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=10) as answer:
            return json.load(answer)


def rehearse(archive: Path, version: str) -> None:
    """Go through the steps.

    Args:
        archive: The image, as `docker save` wrote it.
        version: The version the image was built as.
    """
    docker("load", "--input", str(archive))
    base = f"FROM {IMAGE}:{version}\n"
    docker(
        "build",
        "--quiet",
        "--tag",
        f"{IMAGE}:{PREVIOUS}",
        "-",
        text=f"{base}ENV APP_VERSION={PREVIOUS}\n",
    )
    docker("build", "--quiet", "--tag", f"{IMAGE}:{BROKEN}", "-", text=f'{base}CMD ["false"]\n')
    with tempfile.TemporaryDirectory() as folder:
        environment = Environment(Path(folder) / "deploy")
        try:
            expect("the previous version deploys", environment.release("deploy", PREVIOUS))
            environment.add_item("kept")
            deployed = environment.release("deploy", version, "--archive", str(archive))
            expect("the new version deploys", deployed and environment.version() == version)
            rolled_back = environment.release("rollback")
            expect(
                "the rollback puts the previous version back",
                rolled_back and environment.version() == PREVIOUS,
            )
            expect("the data is still there", environment.items() == ["kept"])
            refused = not environment.release("deploy", BROKEN)
            expect("a version that cannot start is refused", refused)
            expect("the one before is still in service", environment.version() == PREVIOUS)
        finally:
            environment.remove()
            docker("image", "rm", f"{IMAGE}:{PREVIOUS}", f"{IMAGE}:{BROKEN}")


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(
        description="Prove a deployment and a rollback on this machine."
    )
    parser.add_argument("archive", type=Path, help="the image, as docker save wrote it")
    parser.add_argument("version", help="the version it was built as")
    args = parser.parse_args()
    rehearse(args.archive.resolve(), args.version)
    print("Deployment and rollback rehearsed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
