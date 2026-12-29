"""Deploy a version on this machine, or go back to the one before.

Usage, on the machine that runs the environment:
    python3 release.py deploy <version> [--archive image.tar.gz]
    python3 release.py rollback
    python3 release.py status
    python3 release.py alerts

`deploy` loads the image, applies its migrations, starts it, and waits until
`/health` answers with that version and `/items` refuses a caller without a
token. If that fails, the version that was running is started again and the
command fails. `rollback` starts the previous version, checked the same way.

A rollback changes the application, never the schema: each migration must
leave a schema the previous version can run on (add first, remove in a later
release).

`deploy` starts the monitor too, and `alerts` prints, as JSON, the version in
service and the alerts of `alerts.yml` that are raised. A monitor that does not
answer is an alert of its own, `MonitorDown`.

On first use it writes random passwords and the API token to `.env` beside
this file, readable by its owner only. `releases.json` holds the versions
deployed, oldest first. It needs Docker with Compose, Python 3.10 or later,
and nothing else.

Exit codes: 0 done; 1 the version asked for is not running.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path(__file__).resolve().parent
ENV_FILE = HOME / ".env"
HISTORY_FILE = HOME / "releases.json"
IMAGE = "starter-app"
KEPT = 5
WAIT_SECONDS = int(os.environ.get("RELEASE_WAIT_SECONDS", "60"))


class ReleaseError(Exception):
    """The version asked for could not be put in service."""


def ensure_secrets() -> None:
    """Write `.env` with new secrets, unless it exists."""
    if ENV_FILE.exists():
        return
    names = ("OWNER_DB_PASSWORD", "APP_DB_PASSWORD", "API_TOKEN")
    lines = [f"{name}={secrets.token_hex(24)}\n" for name in names]
    lines.append(f"PORT={os.environ.get('PORT', '8000')}\n")
    with os.fdopen(os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        file.writelines(lines)


def compose(version: str, *args: str) -> None:
    """Run Docker Compose for one version of the application.

    Args:
        version: The version whose image is used.
        *args: The arguments of Compose.

    Raises:
        ReleaseError: The command failed.
    """
    command = ["docker", "compose", "--project-directory", str(HOME), *args]
    environment = os.environ | {"APP_IMAGE": f"{IMAGE}:{version}"}
    if subprocess.run(command, env=environment, check=False).returncode != 0:
        raise ReleaseError(f"failed: docker compose {' '.join(args)}")


def port() -> str:
    """Read the port the application is published on.

    Returns:
        The port written in `.env`.
    """
    found = re.search(r"(?m)^PORT=(\d+)$", ENV_FILE.read_text(encoding="utf-8"))
    return found.group(1) if found else "8000"


def get(path: str) -> tuple[int, str]:
    """Ask the running application for a page.

    Args:
        path: The path, with its leading slash.

    Returns:
        The HTTP status and the body; status 0 when nothing answers.
    """
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port()}{path}", timeout=5) as answer:
            return answer.status, answer.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, ""
    except (OSError, ValueError):
        return 0, ""


def running_version() -> str | None:
    """Ask the application which version it is.

    Returns:
        The version, or None when the application is not healthy.
    """
    status, body = get("/health")
    try:
        return str(json.loads(body)["version"]) if status == 200 else None
    except (ValueError, KeyError, TypeError):
        return None


def start(version: str) -> None:
    """Start a version and wait until it is the one that answers.

    Args:
        version: The version to start; its image is on this machine.

    Raises:
        ReleaseError: It did not start, is unhealthy, or answers without a token.
    """
    compose(version, "up", "--detach", "--no-deps", "--pull", "never", "app")
    deadline = time.monotonic() + WAIT_SECONDS
    while running_version() != version:
        if time.monotonic() > deadline:
            compose(version, "logs", "--tail", "30", "app")
            raise ReleaseError(f"{version} was not healthy after {WAIT_SECONDS} seconds")
        time.sleep(0.5)
    if get("/items")[0] != 401:
        raise ReleaseError(f"{version} does not refuse a caller without a token")


def raised_alerts() -> list[dict[str, str]]:
    """Ask the monitor which alerts are raised.

    Returns:
        For each one its `name`, the `target` it guards, `since` when, the
        `value` read, and a `summary`.
    """
    command = ["docker", "compose", "--project-directory", str(HOME), "port", "monitor", "9090"]
    environment = os.environ | {"APP_IMAGE": "none"}
    try:
        found = subprocess.run(
            command, env=environment, capture_output=True, text=True, check=True, timeout=30
        )
        address = f"http://{found.stdout.strip()}/api/v1/alerts"
        with urllib.request.urlopen(address, timeout=10) as answer:
            alerts = json.load(answer)["data"]["alerts"]
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        summary = "The monitor does not answer, so nothing watches the service."
        return [{"name": "MonitorDown", "target": "", "since": "", "value": "", "summary": summary}]
    return [
        {
            "name": str(alert["labels"]["alertname"]),
            "target": str(alert["labels"].get("target", "")),
            "since": str(alert.get("activeAt", ""))[:19] + "Z",
            "value": str(alert.get("value", "")),
            "summary": str(alert.get("annotations", {}).get("summary", "")),
        }
        for alert in alerts
        if alert.get("state") == "firing"
    ]


def read_history() -> list[str]:
    """Read which versions were deployed.

    Returns:
        The versions, oldest first; the last one is in service.
    """
    if not HISTORY_FILE.exists():
        return []
    return [str(v) for v in json.loads(HISTORY_FILE.read_text(encoding="utf-8"))]


def write_history(versions: list[str]) -> None:
    """Record the versions, and delete the images that are no longer kept.

    Args:
        versions: The versions, oldest first; the last one is in service.
    """
    kept = versions[-KEPT:]
    draft = HISTORY_FILE.with_suffix(".tmp")
    draft.write_text(json.dumps(kept) + "\n", encoding="utf-8")
    draft.replace(HISTORY_FILE)
    for old in set(versions) - set(kept):
        subprocess.run(["docker", "image", "rm", f"{IMAGE}:{old}"], check=False)


def deploy(version: str, archive: Path | None) -> None:
    """Put a new version in service, or keep the current one.

    Args:
        version: The version to deploy.
        archive: The image, as `docker save` wrote it; None when already loaded.

    Raises:
        ReleaseError: The new version is not in service, and the one before
            still is; or it is in service and the monitor did not start.
    """
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", version):
        raise ReleaseError("a version holds letters, digits, dots, dashes and underscores")
    history = read_history()
    if archive is not None:
        subprocess.run(["docker", "load", "--input", str(archive)], check=True)
    ensure_secrets()
    compose(version, "up", "--detach", "--wait", "db")
    # A migration that fails is undone by the database, and the old version still runs.
    compose(version, "run", "--rm", "--pull", "never", "migrate")
    try:
        start(version)
    except ReleaseError:
        if history:
            print(f"{version} failed; starting {history[-1]} again", flush=True)
            start(history[-1])
        else:
            compose(version, "stop", "app")
        raise
    write_history([v for v in history if v != version] + [version])
    print(f"In service: {version}", flush=True)
    # Started anew each time, so that it reads the rules that came with this version.
    compose(version, "up", "--detach", "--no-deps", "--force-recreate", "monitor")


def rollback() -> None:
    """Put the previous version back in service.

    Raises:
        ReleaseError: There is no previous version, or it did not start.
    """
    history = read_history()
    if len(history) < 2:
        raise ReleaseError("there is no previous version to go back to")
    try:
        start(history[-2])
    except ReleaseError:
        print(f"{history[-2]} failed; starting {history[-1]} again", flush=True)
        start(history[-1])
        raise
    write_history(history[:-1])
    print(f"Rolled back from {history[-1]}. In service: {history[-2]}")


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Deploy a version, or go back to the one before.")
    commands = parser.add_subparsers(dest="command", required=True)
    deploying = commands.add_parser("deploy", help="put a version in service")
    deploying.add_argument("version")
    deploying.add_argument("--archive", type=Path, help="the image, as docker save wrote it")
    commands.add_parser("rollback", help="go back to the previous version")
    commands.add_parser("status", help="say what is in service")
    commands.add_parser("alerts", help="print the alerts that are raised, as JSON")
    args = parser.parse_args()
    try:
        if args.command == "deploy":
            deploy(args.version, args.archive)
        elif args.command == "rollback":
            rollback()
        elif args.command == "alerts":
            version = running_version() if ENV_FILE.exists() else None
            print(json.dumps({"version": version or "", "alerts": raised_alerts()}))
        else:
            version = running_version() if ENV_FILE.exists() else None
            print(f"In service: {version or 'nothing healthy'}. Deployed: {read_history()}")
            return 0 if version else 1
    except (ReleaseError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
