"""The environments on this machine: each has its own database, network and access code.

They run the image and the file `deploy/application.yaml` that go to OpenShift,
under a user number the image does not know, as OpenShift does.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime

from environments import Settings, render, version_of
from image import NAME, Refused, build, local_name, run
from machine import POSTGRES, ROOT, setting

KEPT = ROOT / "var" / "environments"
# Any number the image was not made for. OpenShift takes a larger one.
RUN_AS = "\n        runAsUser: 23456\n        runAsGroup: 0"
START_SECONDS = 90


class Laptop:
    """One environment on this machine.

    Attributes:
        name: Its name.
        address: Where it answers.
        state: What it runs and its secrets; empty when it was never started.
    """

    def __init__(self, name: str, settings: Settings) -> None:
        """Read what is known of an environment.

        Args:
            name: Its name.
            settings: Its settings.
        """
        self.name = name
        self.address = f"http://127.0.0.1:{settings['port']}"
        self._settings = settings
        self._app = f"{NAME}-{name}"
        self._file = KEPT / f"{name}.json"
        known = self._file.is_file()
        self.state: dict[str, str] = json.loads(self._file.read_text("utf-8")) if known else {}

    def _podman(self, *command: str, given: str | None = None, check: bool = True) -> str:
        """Run Podman and read what it prints.

        Args:
            *command: Its arguments.
            given: What to send it.
            check: Whether a failure stops everything.

        Returns:
            What it printed.

        Raises:
            Refused: It is missing, or it failed.
        """
        if shutil.which("podman") is None:
            raise Refused("the environments on this machine need Podman")
        done = subprocess.run(
            ["podman", *command], input=given, capture_output=True, text=True, check=False
        )
        if check and done.returncode != 0:
            raise Refused(f"podman {command[0]} failed: {done.stderr.strip()}")
        return done.stdout.strip()

    def _save(self, **changes: str) -> None:
        """Keep what the environment runs, for this user only.

        Args:
            **changes: What changed.
        """
        self.state |= changes
        KEPT.mkdir(parents=True, exist_ok=True)
        self._file.touch(mode=0o600)
        self._file.write_text(json.dumps(self.state, indent=2) + "\n", encoding="utf-8")

    def _database(self) -> None:
        """Start the database, and create it the first time.

        Raises:
            Refused: It did not start.
        """
        database = f"{self._app}-db"
        if "owner" not in self.state:
            words = {name: secrets.token_hex(16) for name in ("owner", "app")}
            self._save(**words, code=secrets.token_hex(16))
        exists = subprocess.run(["podman", "container", "exists", database], check=False)
        if exists.returncode != 0:
            self._podman("network", "create", "--ignore", self._app)
            create = ["create", "--name", database, "--network", self._app]
            create += ["--volume", f"{database}:/var/lib/postgresql", "--env-file"]
            # By a file, so that no password is in the list of running commands.
            lines = [
                "POSTGRES_USER=owner",
                "POSTGRES_DB=app",
                f"POSTGRES_PASSWORD={self.state['owner']}",
                f"APP_DB_PASSWORD={self.state['app']}",
            ]
            settings = self._file.with_suffix(".env")
            settings.touch(mode=0o600)
            settings.write_text("\n".join(lines))
            try:
                self._podman(*create, str(settings), setting("images", "postgres", POSTGRES))
            finally:
                settings.unlink()
            script = f"{database}:/docker-entrypoint-initdb.d/init-db.sh"
            self._podman("cp", str(ROOT / "deploy" / "init-db.sh"), script)
        self._podman("start", database)
        ready = ["exec", database, "pg_isready", "-h", "127.0.0.1", "-U", "owner", "-d", "app"]
        deadline = time.monotonic() + START_SECONDS
        while "accepting" not in self._podman(*ready, check=False):
            if time.monotonic() > deadline:
                raise Refused(f"the database did not start; see: podman logs {database}")
            time.sleep(0.5)

    def _url(self, role: str) -> str:
        """Write the address of the database for one of its roles.

        Args:
            role: `owner` or `app`.

        Returns:
            The address, with the password.
        """
        return f"postgresql+psycopg://{role}:{self.state[role]}@{self._app}-db:5432/app"

    def _migrate(self, image: str) -> None:
        """Bring the database's schema to what an image needs.

        Args:
            image: The image.

        Raises:
            Refused: The migration failed; the version in service was not touched.
        """
        command = ["podman", "run", "--rm", "--network", self._app, "--read-only"]
        command += ["--env", "MIGRATION_DATABASE_URL", image, "alembic", "upgrade", "head"]
        environment = os.environ | {"MIGRATION_DATABASE_URL": self._url("owner")}
        done = subprocess.run(command, env=environment, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise Refused(f"the migration failed; nothing else changed:\n{done.stderr.strip()}")

    def _play(self, image: str) -> None:
        """Put an image in service in place of the one that is, and wait for it to answer.

        Args:
            image: The image.

        Raises:
            Refused: It does not answer.
        """
        secret = {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {"name": self._app},
            "stringData": {"DATABASE_URL": self._url("app"), "API_TOKEN": self.state["code"]},
        }
        rendered = render("application.yaml", self._settings, image, self._app, RUN_AS)
        play = ["kube", "play", "--replace", "--network", self._app]
        play += ["--publish", f"127.0.0.1:{self._settings['port']}:8000", "-"]
        self._podman(*play, given=f"{json.dumps(secret)}\n---\n{rendered}")
        deadline = time.monotonic() + START_SECONDS
        while self.answers() != version_of(image):
            if time.monotonic() > deadline:
                raise Refused(f"version {version_of(image)} does not answer; see: logs {self.name}")
            time.sleep(0.5)

    def answers(self) -> str:
        """Ask the application which version it is.

        Returns:
            The version, empty when it does not answer.
        """
        try:
            with urllib.request.urlopen(f"{self.address}/health", timeout=5) as answer:
                return str(json.load(answer)["version"])
        except (OSError, ValueError, KeyError):
            return ""

    def up(self, image: str) -> None:
        """Put a version in service. When it does not answer, the one before comes back.

        Args:
            image: Its image; empty for the one the environment before this one runs, and
                in the first environment for the files as they are now.

        Raises:
            Refused: There is no such version, or it does not work.
        """
        source = str(self._settings.get("from") or "")
        if not image and source:
            image = Laptop(source, {"port": 0}).state.get("image", "")
            if not image:
                raise Refused(f"{source} runs nothing yet: python3 tools/deploy.py up {source}")
            if version_of(image).endswith("-changed"):
                raise Refused(
                    f"{source} runs files that are not committed. Commit them, run "
                    f"`python3 tools/deploy.py up {source}`, then this again"
                )
        elif not image:
            image = local_name(build())
        elif subprocess.run(["podman", "image", "exists", image], check=False).returncode != 0:
            if image.startswith("localhost/"):
                raise Refused(f"there is no image {image} on this machine")
            run(["podman", "pull", image])
        before = self.state.get("image", "")
        self._database()
        self._migrate(image)
        try:
            self._play(image)
        except Refused as error:
            if not before or before == image:
                raise
            self._play(before)
            raise Refused(f"{error}\nVersion {version_of(before)} is back in service") from error
        moment = datetime.now().astimezone().isoformat(timespec="minutes")
        if before != image:
            self._save(previous=before)
        self._save(image=image, since=moment)

    def rollback(self) -> None:
        """Put the version before back in service. The database stays as it is.

        Raises:
            Refused: There is none, or it does not answer.
        """
        previous = self.state.get("previous", "")
        if not previous:
            raise Refused(f"{self.name} has had one version only: there is nothing to go back to")
        self._database()
        self._play(previous)
        moment = datetime.now().astimezone().isoformat(timespec="minutes")
        self._save(image=previous, previous=self.state["image"], since=moment)

    def stop(self) -> None:
        """Stop it. Its data stays, and `up` starts it again."""
        for pod in self._podman("pod", "ls", "--format", "{{.Name}}").split():
            if pod.startswith(f"{self._app}-pod"):
                self._podman("pod", "rm", "--force", pod)
        self._podman("stop", "--ignore", f"{self._app}-db")

    def reset(self) -> None:
        """Remove it with its data."""
        self.stop()
        self._podman("rm", "--force", "--ignore", f"{self._app}-db")
        self._podman("volume", "rm", "--force", f"{self._app}-db")
        self._podman("network", "rm", "--force", self._app)
        self._podman("secret", "rm", self._app, check=False)
        self._file.unlink(missing_ok=True)
        self.state = {}

    def logs(self) -> None:
        """Print what the application wrote."""
        run(["podman", "logs", f"{self._app}-pod-app"])

    def request(self, method: str, path: str, body: dict[str, str] | None = None) -> str:
        """Call the service with the access code.

        Args:
            method: The method.
            path: The address below `/api`.
            body: What to send, as JSON.

        Returns:
            The answer.

        Raises:
            Refused: The service refused, or did not answer.
        """
        headers = {
            "Authorization": f"Bearer {self.state['code']}",
            "Content-Type": "application/json",
        }
        content = json.dumps(body).encode() if body else None
        asked = urllib.request.Request(f"{self.address}/api{path}", content, headers, method=method)
        try:
            with urllib.request.urlopen(asked, timeout=10) as answer:
                return str(answer.read().decode())
        except urllib.error.URLError as error:
            raise Refused(f"{method} {path} on {self.name}: {error}") from error
