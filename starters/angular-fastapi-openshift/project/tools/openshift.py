"""The environments on OpenShift, reached with `oc` and your own sign-in."""

from __future__ import annotations

import base64
import getpass
import json
import os
import secrets
import shutil
import subprocess
import time
from pathlib import Path

from environments import Settings, render, version_of
from image import NAME, Refused
from machine import ROOT

SECONDS = 600


class OpenShift:
    """One environment on OpenShift."""

    def __init__(self, name: str, settings: Settings) -> None:
        """Remember an environment; nothing is reached yet.

        Args:
            name: Its name.
            settings: Its settings.
        """
        self.name = name
        self._settings = settings

    def _oc(self, *command: str, given: str | None = None, check: bool = True) -> str:
        """Run `oc` in the environment's project and read what it prints.

        Args:
            *command: Its arguments.
            given: What to send it.
            check: Whether a failure stops everything.

        Returns:
            What it printed; empty when it failed and that is allowed.

        Raises:
            Refused: The project is not set, `oc` is missing, or it failed.
        """
        project = str(self._settings.get("project") or "")
        if not project:
            raise Refused(f'set "project" of {self.name} in deploy/environments.json')
        oc = shutil.which("oc") or shutil.which("kubectl")
        if oc is None:
            raise Refused("oc is missing; docs/company.md says where to get it")
        done = subprocess.run(
            [oc, "--namespace", project, *command],
            input=given,
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode != 0:
            if check:
                raise Refused(f"oc {command[0]} failed: {done.stderr.strip()}")
            return ""
        return done.stdout.strip()

    def secrets(self) -> None:
        """Ask for the addresses of the database, and keep them in the project.

        They can come from the variables DATABASE_URL and MIGRATION_DATABASE_URL instead.
        The access code is made here the first time, printed once, and kept afterwards.
        """
        asked = {
            "DATABASE_URL": "Database, as the role of the application",
            "MIGRATION_DATABASE_URL": "Database, as its owner",
        }
        print("An address reads: postgresql+psycopg://<role>:<password>@<host>:5432/<database>")
        given = {
            key: os.environ.get(key) or getpass.getpass(f"{text}: ") for key, text in asked.items()
        }
        kept = self._oc(
            "get", "secret", NAME, "--ignore-not-found", "--output", "jsonpath={.data.API_TOKEN}"
        )
        code = base64.b64decode(kept).decode() if kept else secrets.token_hex(16)
        self._keep(NAME, {"DATABASE_URL": given["DATABASE_URL"], "API_TOKEN": code})
        self._keep(f"{NAME}-owner", {"MIGRATION_DATABASE_URL": given["MIGRATION_DATABASE_URL"]})
        print("The access code is unchanged." if kept else f"Access code, shown once: {code}")

    def _keep(self, name: str, content: dict[str, str]) -> None:
        """Write a secret in the project.

        Args:
            name: Its name.
            content: Its values by their names.
        """
        data = {key: base64.b64encode(value.encode()).decode() for key, value in content.items()}
        secret = {"apiVersion": "v1", "kind": "Secret", "metadata": {"name": name}, "data": data}
        # On the server's side, so that no copy of the secret is left in an annotation.
        apply = ["apply", "--server-side", "--field-manager", "deploy", "--filename", "-"]
        self._oc(*apply, given=json.dumps(secret))

    def _migrate(self, image: str, described: str) -> None:
        """Bring the database's schema to what an image needs.

        Args:
            image: The image.
            described: The job that does it.

        Raises:
            Refused: It failed; the application was not touched.
        """
        job = f"job/{NAME}-migrate-{version_of(image)}"
        self._oc("delete", job, "--ignore-not-found")
        self._oc("apply", "--filename", "-", given=described)
        ended = 'jsonpath={.status.conditions[?(@.status=="True")].type}'
        deadline = time.monotonic() + SECONDS
        while True:
            state = self._oc("get", job, "--output", ended)
            if "Complete" in state:
                return
            if "Failed" in state or time.monotonic() > deadline:
                said = self._oc("logs", job, check=False)
                raise Refused(f"the migration failed; the application was not touched:\n{said}")
            time.sleep(2)

    def files(self, image: str) -> dict[str, str]:
        """Write what describes a version there, in the order to apply it.

        Args:
            image: Its image.

        Returns:
            The content of each file by its name.
        """
        application = [
            render(name, self._settings, image) for name in ("network.yaml", "application.yaml")
        ]
        return {
            "1-migrate.yaml": render("migrate.yaml", self._settings, image),
            "2-application.yaml": "---\n".join(application),
        }

    def up(self, image: str) -> None:
        """Put a version in service. When it does not become ready, the one before stays.

        Args:
            image: Its image, in the registry.

        Raises:
            Refused: The migration failed, or the version did not become ready.
        """
        if not self._oc("get", "secret", NAME, "--ignore-not-found", "--output", "name"):
            raise Refused(f"no secret there yet: python3 tools/deploy.py secrets {self.name}")
        files = self.files(image)
        self._migrate(image, files["1-migrate.yaml"])
        self._oc("apply", "--filename", "-", given=files["2-application.yaml"])
        try:
            self._oc("rollout", "status", f"deployment/{NAME}", f"--timeout={SECONDS // 2}s")
        except Refused as error:
            said = self._oc("logs", f"deployment/{NAME}", "--tail=20", check=False)
            self._oc("rollout", "undo", f"deployment/{NAME}", check=False)
            raise Refused(f"{error}\n{said}\nThe version before was kept") from error

    def rollback(self) -> None:
        """Put the version before back in service. The database stays as it is."""
        self._oc("rollout", "undo", f"deployment/{NAME}")
        self._oc("rollout", "status", f"deployment/{NAME}", f"--timeout={SECONDS // 2}s")

    def running(self) -> str:
        """Ask which version is in service.

        Returns:
            Its image; empty when there is none, or no answer.
        """
        where = "jsonpath={.spec.template.spec.containers[0].image}"
        try:
            return self._oc("get", "deployment", NAME, "--output", where, check=False)
        except Refused:
            return ""

    def package(self, image: str) -> Path:
        """Write the files of a version for another tool to deploy.

        Args:
            image: Its image, in the registry.

        Returns:
            The folder that holds them.
        """
        folder = ROOT / "var" / "package" / f"{self.name}-{version_of(image)}"
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in self.files(image).items():
            (folder / name).write_text(content, encoding="utf-8", newline="\n")
        return folder
