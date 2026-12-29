"""Prove deployments and a rollback on this machine, with the real release script.

Usage:
    python3 tools/rehearse.py <image archive> <version>

In an environment of its own, removed at the end, it:
1. deploys a stand-in for the previous version and stores an item;
2. offers the version in the archive without a signature, signed by a stranger,
   under another version, and altered after signing, and sees each refused;
3. deploys it the way staging receives it, and sees no request fail meanwhile;
4. rolls back, and finds the item still there;
5. deploys a version that cannot start, and sees the one before kept in service;
6. gives a version with a defect to 1 caller in 5, and sees it taken back;
7. does the same with the good version, and sees it put in service;
8. stops the application, and sees the monitor raise an alert and withdraw it.

The stand-ins have the same code under another version number: this proves the
release path, not that an older release runs on a newer schema. The records are
signed with a key made for the rehearsal.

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
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
IMAGE = "starter-app"
PREVIOUS, BROKEN, FAULTY = "rehearsal-previous", "rehearsal-broken", "rehearsal-faulty"
# Healthy, and refuses a caller without a token, yet fails to list the items.
DEFECT = (
    'def _fail(self): raise RuntimeError("a planted defect")',
    "ItemService.list_all = _fail",
)
SHARE, WATCH_MINUTES = 20, 2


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

    ALERT_SECONDS = 180

    def __init__(self, home: Path) -> None:
        """Copy the release files.

        Args:
            home: A folder that does not exist yet.
        """
        self.home = home
        shutil.copytree(
            ROOT / "deploy",
            home,
            ignore=shutil.ignore_patterns(".env", "releases.json", "records", "__pycache__"),
        )
        with socket.socket() as free, socket.socket() as other:
            free.bind(("127.0.0.1", 0))
            other.bind(("127.0.0.1", 0))
            self.port, monitor = str(free.getsockname()[1]), str(other.getsockname()[1])
        self._variables = os.environ | {
            "COMPOSE_PROJECT": f"rehearsal-{os.getpid()}",
            "PORT": self.port,
            "MONITOR_PORT": monitor,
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

    def trust(self, public_key: Path) -> None:
        """Name the key that signs the builds, as a person does on a real machine.

        Args:
            public_key: The public half of it.
        """
        line = f'build namespaces="build-record" {public_key.read_text(encoding="utf-8")}'
        (self.home / "builders").write_text(line, encoding="utf-8")

    @contextmanager
    def callers(self) -> Iterator[Counter[tuple[int, str]]]:
        """Ask for the items about 20 times a second, as callers without cookies.

        Yields:
            How many requests got each HTTP status; 0 when nothing answered.
        """
        seen: Counter[tuple[int, str]] = Counter()
        stop = threading.Event()

        def call() -> None:
            while not stop.wait(0.05):
                try:
                    self._ask("/items")
                    seen[200, ""] += 1
                except urllib.error.HTTPError as error:
                    seen[error.code, ""] += 1
                except OSError as error:
                    seen[0, str(error)] += 1

        caller = threading.Thread(target=call)
        caller.start()
        try:
            yield seen
        finally:
            stop.set()
            caller.join()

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

    def compose(self, *args: str) -> None:
        """Run Docker Compose on the environment, whatever it returns.

        Args:
            *args: The arguments of Compose.
        """
        command = ["docker", "compose", "--project-directory", str(self.home), *args]
        subprocess.run(command, env=self._variables | {"APP_IMAGE": "none"}, check=False)

    def shows_alerts(self, *names: str) -> bool:
        """Wait until these alerts, and no other, are raised.

        Args:
            *names: The alerts expected.

        Returns:
            False when it did not happen in `ALERT_SECONDS`.
        """
        command = [sys.executable, str(self.home / "release.py"), "alerts"]
        deadline = time.monotonic() + self.ALERT_SECONDS
        while time.monotonic() < deadline:
            shown = subprocess.run(
                command, env=self._variables, check=True, capture_output=True, text=True
            )
            if sorted(a["name"] for a in json.loads(shown.stdout)["alerts"]) == sorted(names):
                return True
            time.sleep(2)
        return False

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


class Builder:
    """Builds stand-ins, and signs records with a key of its own.

    Attributes:
        folder: Where its key and its archives are.
        public_key: The public half of the key.
    """

    def __init__(self, folder: Path) -> None:
        """Make the key.

        Args:
            folder: A folder that does not exist yet.
        """
        folder.mkdir()
        self.folder, self._key = folder, folder / "key"
        self.public_key = folder / "key.pub"
        command = ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "build", "-f"]
        subprocess.run([*command, str(self._key)], check=True)

    def record(self, archive: Path, version: str, *, signed: bool = True) -> Path:
        """Put an archive in a folder of its own, with its record.

        Args:
            archive: The image.
            version: The version to write in the record.
            signed: Whether to sign the record.

        Returns:
            The archive in its new place.
        """
        place = Path(tempfile.mkdtemp(dir=self.folder)) / archive.name
        shutil.copyfile(archive, place)
        tool = [sys.executable, str(ROOT / "tools" / "build_record.py")]
        subprocess.run([*tool, "describe", str(place), version], cwd=ROOT, check=True)
        if signed:
            subprocess.run([*tool, "sign", str(place), "--key", str(self._key)], check=True)
        return place

    def stand_in(self, version: str, base: str, *lines: str) -> Path:
        """Build another version from an image, with its record.

        Args:
            version: The version to build.
            base: The version it starts from.
            *lines: What to change, as lines of a Dockerfile.

        Returns:
            The archive.
        """
        text = "\n".join([f"FROM {IMAGE}:{base}", f"ENV APP_VERSION={version}", *lines, ""])
        docker("build", "--quiet", "--tag", f"{IMAGE}:{version}", "-", text=text)
        archive = self.folder / f"{version}.tar"
        docker("save", "--output", str(archive), f"{IMAGE}:{version}")
        return self.record(archive, version)


def refusals(environment: Environment, builder: Builder, good: Path, version: str) -> None:
    """Offer images whose record does not hold, and see each refused.

    Args:
        environment: Where the previous version runs.
        builder: Whom the environment trusts.
        good: An archive with a record that holds.
        version: The version it was built as.
    """

    def refused(archive: Path, name: str = version) -> bool:
        return not environment.release("deploy", name, "--archive", str(archive))

    expect(
        "an image without a signature is refused",
        refused(builder.record(good, version, signed=False)),
    )
    stranger = Builder(builder.folder / "stranger")
    expect("one signed by a stranger is refused", refused(stranger.record(good, version)))
    expect("one offered as another version is refused", refused(good, "another"))
    altered = builder.record(good, version)
    with altered.open("ab") as file:
        file.write(b"altered")
    expect("one altered after it was signed is refused", refused(altered))
    expect("the version in service is still there", environment.version() == PREVIOUS)


def gradual(environment: Environment, faulty: Path, good: Path, version: str) -> None:
    """Give two versions to a few callers first: one with a defect, then the good one.

    Args:
        environment: Where the previous version runs.
        faulty: The archive of the version with a defect.
        good: The archive of the good version.
        version: The good version.
    """
    slowly = ["--share", str(SHARE), "--watch", str(WATCH_MINUTES)]
    with environment.callers() as seen:
        kept_out = not environment.release("deploy", FAULTY, "--archive", str(faulty), *slowly)
        expect("a version that breaks a target is taken back", kept_out)
        failed, total = seen[500, ""], sum(seen.values())
        print(f"       it failed {failed} of {total} requests", flush=True)
        expect("only a few callers met it", 0 < failed < total * 2 * SHARE / 100)
        expect("the one before is still in service", environment.version() == PREVIOUS)
    with environment.callers() as seen:
        deployed = environment.release("deploy", version, "--archive", str(good), *slowly)
        expect(
            "the good version passes the same way", deployed and environment.version() == version
        )
    print(f"       answers: {dict(seen)}", flush=True)
    expect("no request failed meanwhile", set(seen) == {(200, "")})


def rehearse(archive: Path, version: str) -> None:
    """Go through the steps.

    Args:
        archive: The image, as `docker save` wrote it.
        version: The version the image was built as.
    """
    docker("load", "--input", str(archive))
    with tempfile.TemporaryDirectory() as folder:
        environment = Environment(Path(folder) / "deploy")
        try:
            builder = Builder(Path(folder) / "builder")
            environment.trust(builder.public_key)
            previous = builder.stand_in(PREVIOUS, version)
            broken = builder.stand_in(BROKEN, version, 'CMD ["false"]')
            append = " ".join(f"'{line}'" for line in DEFECT)
            plant = f"RUN printf '%s\\n' {append} >> app/services/items.py"
            faulty = builder.stand_in(FAULTY, version, "USER 0", plant, "USER 10001")
            good = builder.record(archive, version)

            first = environment.release("deploy", PREVIOUS, "--archive", str(previous))
            expect("the previous version deploys", first)
            environment.add_item("kept")
            refusals(environment, builder, good, version)
            with environment.callers() as seen:
                deployed = environment.release("deploy", version, "--archive", str(good))
                expect("the new version deploys", deployed and environment.version() == version)
                rolled_back = environment.release("rollback")
                expect(
                    "the rollback puts the previous version back",
                    rolled_back and environment.version() == PREVIOUS,
                )
            print(f"       answers: {dict(seen)}", flush=True)
            expect("no request failed meanwhile", set(seen) == {(200, "")})
            expect("the data is still there", environment.items() == ["kept"])
            refused = not environment.release("deploy", BROKEN, "--archive", str(broken))
            expect("a version that cannot start is refused", refused)
            expect("the one before is still in service", environment.version() == PREVIOUS)
            gradual(environment, faulty, good, version)
            expect("no alert is raised while it runs", environment.shows_alerts())
            environment.compose("stop", "app")
            expect("stopping it raises ServiceDown", environment.shows_alerts("ServiceDown"))
            environment.compose("start", "app")
            expect("the alert goes once it runs again", environment.shows_alerts())
        finally:
            environment.compose("--profile", "deployment", "down", "--volumes")
            docker("image", "rm", *(f"{IMAGE}:{v}" for v in (PREVIOUS, BROKEN, FAULTY)))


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
