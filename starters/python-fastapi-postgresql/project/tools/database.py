"""A throwaway PostgreSQL in a container, set up like the deployed one."""

from __future__ import annotations

import secrets
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager

from machine import POSTGRES, ROOT, containers, setting

START_SECONDS = 60


@contextmanager
def database() -> Iterator[dict[str, str]]:
    """Run a database for the length of a `with` block, on a free port.

    Yields:
        `TEST_DATABASE_URL`, the owner's URL, and `TEST_APP_DB_PASSWORD`, the
        password of the application's role `app`.

    Raises:
        RuntimeError: Docker and Podman are missing, or the database did not start.
    """
    engine = containers()
    owner, app = secrets.token_hex(16), secrets.token_hex(16)
    init = f"{ROOT}/deploy/init-db.sh:/docker-entrypoint-initdb.d/init-db.sh:ro"
    command = [engine, "run", "--detach", "--rm", "--publish", "127.0.0.1::5432"]
    command += ["--tmpfs", "/var/lib/postgresql", "--volume", init]
    for given in (
        "POSTGRES_USER=owner",
        "POSTGRES_DB=app",
        f"POSTGRES_PASSWORD={owner}",
        f"APP_DB_PASSWORD={app}",
    ):
        command += ["--env", given]
    try:
        image = setting("images", "postgres", POSTGRES)
        started = subprocess.run([*command, image], capture_output=True, text=True, check=False)
    except FileNotFoundError as error:
        raise RuntimeError("the database checks need Docker or Podman") from error
    if started.returncode != 0:
        raise RuntimeError(f"the database did not start: {started.stderr.strip()}")
    container = started.stdout.strip()
    try:
        ready = [
            engine,
            "exec",
            container,
            "pg_isready",
            "-h",
            "127.0.0.1",
            "-U",
            "owner",
            "-d",
            "app",
        ]
        deadline = time.monotonic() + START_SECONDS
        while subprocess.run(ready, capture_output=True, check=False).returncode != 0:
            if time.monotonic() > deadline:
                raise RuntimeError(f"the database was not ready after {START_SECONDS} seconds")
            time.sleep(0.3)
        shown = subprocess.run(
            [engine, "port", container, "5432/tcp"], capture_output=True, text=True, check=True
        )
        port = shown.stdout.split()[0].rsplit(":", 1)[1]
        yield {
            "TEST_DATABASE_URL": f"postgresql+psycopg://owner:{owner}@127.0.0.1:{port}/app",
            "TEST_APP_DB_PASSWORD": app,
        }
    finally:
        subprocess.run([engine, "rm", "--force", container], capture_output=True, check=False)
