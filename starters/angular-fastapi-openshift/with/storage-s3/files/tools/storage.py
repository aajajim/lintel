"""An S3-compatible file storage in a container, for the tests and the environments here.

It is versitygw (Apache-2.0), which keeps each file as a file. It stands in for
the company's own storage and never replaces it.
"""

from __future__ import annotations

import secrets
import subprocess
import time
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager

from machine import containers, setting

IMAGE = "docker.io/versity/versitygw:v1.12.0"
BUCKET = "files"
PORT = 7070
START_SECONDS = 60
# A folder is a bucket, private because nothing opens it.
SERVE = (
    f"mkdir -p /data/meta /data/buckets/{BUCKET} && "
    "exec versitygw --health /health posix --sidecar /data/meta /data/buckets"
)


def run_arguments() -> list[str]:
    """List what to give the container command after its own options.

    Returns:
        The image, and what it starts.
    """
    return ["--entrypoint", "sh", setting("images", "storage", IMAGE), "-c", SERVE]


def account(access_key: str, secret_key: str) -> dict[str, str]:
    """Name the account as the server wants it.

    Args:
        access_key: Its name.
        secret_key: Its secret.

    Returns:
        The server's environment.
    """
    return {"ROOT_ACCESS_KEY": access_key, "ROOT_SECRET_KEY": secret_key}


def connection(endpoint: str, access_key: str, secret_key: str) -> dict[str, str]:
    """Name what the application needs to reach a storage.

    Args:
        endpoint: Its address.
        access_key: The name of the account.
        secret_key: Its secret.

    Returns:
        The application's settings.
    """
    return {
        "S3_ENDPOINT": endpoint,
        "S3_BUCKET": BUCKET,
        "S3_ACCESS_KEY": access_key,
        "S3_SECRET_KEY": secret_key,
    }


@contextmanager
def storage() -> Iterator[dict[str, str]]:
    """Run a storage for the length of a `with` block, on a free port.

    Yields:
        The settings the application needs to reach it.

    Raises:
        RuntimeError: Docker and Podman are missing, or it did not start.
    """
    engine, access_key, secret_key = containers(), secrets.token_hex(8), secrets.token_hex(16)
    command = [engine, "run", "--detach", "--rm", "--publish", f"127.0.0.1::{PORT}"]
    command += ["--tmpfs", "/data"]
    for name, value in account(access_key, secret_key).items():
        command += ["--env", f"{name}={value}"]
    try:
        started = subprocess.run(
            [*command, *run_arguments()], capture_output=True, text=True, check=False
        )
    except FileNotFoundError as error:
        raise RuntimeError("the file storage needs Docker or Podman") from error
    if started.returncode != 0:
        raise RuntimeError(f"the file storage did not start: {started.stderr.strip()}")
    container = started.stdout.strip()
    try:
        shown = subprocess.run(
            [engine, "port", container, f"{PORT}/tcp"], capture_output=True, text=True, check=True
        )
        endpoint = f"http://127.0.0.1:{shown.stdout.split()[0].rsplit(':', 1)[1]}"
        deadline = time.monotonic() + START_SECONDS
        while not answers(endpoint):
            if time.monotonic() > deadline:
                raise RuntimeError(f"the file storage was not ready after {START_SECONDS} seconds")
            time.sleep(0.2)
        yield connection(endpoint, access_key, secret_key)
    finally:
        subprocess.run([engine, "rm", "--force", container], capture_output=True, check=False)


def answers(endpoint: str) -> bool:
    """Ask a storage whether it is ready.

    Args:
        endpoint: Its address.

    Returns:
        True when it is.
    """
    try:
        with urllib.request.urlopen(f"{endpoint}/health", timeout=2) as answer:
            return bool(answer.status == 200)
    except OSError:
        return False
