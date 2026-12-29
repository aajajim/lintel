"""Put a version in service on this machine, or go back to the one before.

Usage, on the machine that runs the environment:
    python3 release.py deploy <version> --archive image.tar.gz [--share 10 --watch 15]
    python3 release.py rollback
    python3 release.py status
    python3 release.py alerts

`deploy` first verifies the archive against `record.json`, its signature
`record.json.sig` and `components.json`, all beside it. The signature must be
by a key in `builders`, a file a person puts beside this one. Then it loads the
image, applies its migrations and starts it as `next`, beside the version in
service. Once `next` is healthy and refuses a caller without a token, it takes
over, and nobody meets a stopped service.

With `--share`, `next` first gets that percentage of the callers, for `--watch`
minutes. It is taken back when it stops being healthy, when an alert of
`alerts.yml` marked `release: next` is raised, or when too few requests reached
it to tell. Whatever fails, the version in service stays there and the command
fails. `rollback` puts the previous version in service, checked the same way.

A rollback changes the application, never the schema: each migration must
leave a schema the previous version can run on (add first, remove in a later
release). While a version is tried, both run on the same schema.

`deploy` starts the monitor too, and `alerts` prints, as JSON, the version in
service and the alerts of `alerts.yml` that are raised on it. A monitor that
does not answer is an alert of its own, `MonitorDown`.

On first use it writes random passwords and the API token to `.env` beside
this file, readable by its owner only. `releases.json` holds the versions
deployed, oldest first, and `records/` the record and the component list of
each. It needs Docker with Compose, `ssh-keygen`, Python 3.10 or later, and
nothing else.

Exit codes: 0 done; 1 the version asked for is not in service.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

HOME = Path(__file__).resolve().parent
ENV_FILE = HOME / ".env"
HISTORY_FILE = HOME / "releases.json"
IMAGE = "starter-app"
KEPT = 5
WAIT_SECONDS = int(os.environ.get("RELEASE_WAIT_SECONDS", "60"))
BUILDERS = HOME / "builders"
SIGNATURE = ["-I", "build", "-n", "build-record"]  # who signs, and what for
RECORDS = HOME / "records"
RECORD_FILES = ("record.json", "record.json.sig", "components.json")
SHARE_FILE = HOME / "proxy" / "share.inc"
FEWEST_REQUESTS = 50
FORGET_SECONDS = 3  # for longer than this, the proxy does not remember an address
# Runs inside the container: prints the status and the body of a page.
ASK = """
import sys, urllib.error, urllib.request
try:
    answer = urllib.request.urlopen("http://127.0.0.1:8000" + sys.argv[1], timeout=5)
except urllib.error.HTTPError as error:
    answer = error
print(answer.status, answer.read().decode())
"""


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


def verify(version: str, archive: Path) -> None:
    """Make sure an archive is the one a trusted builder built as this version.

    Args:
        version: The version asked for.
        archive: The image; its record, signature and component list are beside it.

    Raises:
        ReleaseError: It is not, or nothing says so.
    """
    if not BUILDERS.is_file():
        raise ReleaseError(f"{BUILDERS} does not exist: it names the key that signs the builds")
    missing = [name for name in RECORD_FILES if not archive.with_name(name).is_file()]
    if missing:
        raise ReleaseError(f"the image has no build record: {', '.join(missing)} missing")
    record = archive.with_name("record.json").read_bytes()
    command = ["ssh-keygen", "-Y", "verify", "-f", str(BUILDERS), *SIGNATURE]
    command += ["-s", str(archive.with_name("record.json.sig"))]
    if subprocess.run(command, input=record, stdout=subprocess.DEVNULL, check=False).returncode:
        raise ReleaseError("the build record is not signed by a key in builders")
    said = json.loads(record)
    built = said["predicate"]["buildDefinition"]["externalParameters"]["version"]
    if built != version:
        raise ReleaseError(f"the build record is for the version {built}")
    digests = {subject["name"]: subject["digest"]["sha256"] for subject in said["subject"]}
    for path in (archive, archive.with_name("components.json")):
        with path.open("rb") as file:
            total = hashlib.sha256()
            while block := file.read(1 << 20):
                total.update(block)
        if digests.get(path.name) != total.hexdigest():
            raise ReleaseError(f"{path.name} is not the file that was built")


def port() -> str:
    """Read the port the environment is published on.

    Returns:
        The port written in `.env`.
    """
    found = re.search(r"(?m)^PORT=(\d+)$", ENV_FILE.read_text(encoding="utf-8"))
    return found.group(1) if found else "8000"


def version_in(status: int, body: str) -> str | None:
    """Read the version from an answer to `/health`.

    Args:
        status: The HTTP status.
        body: The body.

    Returns:
        The version, or None when the application is not healthy.
    """
    try:
        return str(json.loads(body)["version"]) if status == 200 else None
    except (ValueError, KeyError, TypeError):
        return None


def running_version() -> str | None:
    """Ask, the way a caller does, which version is in service.

    Returns:
        The version, or None when the application is not healthy.
    """
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port()}/health", timeout=5) as answer:
            return version_in(answer.status, answer.read().decode())
    except (OSError, ValueError):
        return None


def ask(service: str, path: str) -> tuple[int, str]:
    """Ask one of the two releases for a page, from inside its container.

    Args:
        service: `app` or `next`.
        path: The path, with its leading slash.

    Returns:
        The HTTP status and the body; status 0 when nothing answers.
    """
    command = ["docker", "compose", "--project-directory", str(HOME), "exec", "-T", service]
    done = subprocess.run(
        [*command, "python", "-c", ASK, path],
        env=os.environ | {"APP_IMAGE": "none"},
        capture_output=True,
        text=True,
        check=False,
    )
    status, _, body = done.stdout.partition(" ")
    return (int(status), body) if done.returncode == 0 and status.isdigit() else (0, "")


def start(service: str, version: str) -> None:
    """Start a version as one of the two releases, and wait until it answers.

    Args:
        service: `app` or `next`.
        version: The version to start; its image is on this machine.

    Raises:
        ReleaseError: It did not start, is unhealthy, or answers without a token.
    """
    compose(version, "up", "--detach", "--no-deps", "--pull", "never", service)
    deadline = time.monotonic() + WAIT_SECONDS
    while version_in(*ask(service, "/health")) != version:
        if time.monotonic() > deadline:
            compose(version, "logs", "--tail", "30", service)
            raise ReleaseError(f"{version} was not healthy after {WAIT_SECONDS} seconds")
        time.sleep(0.5)
    if ask(service, "/items")[0] != 401:
        raise ReleaseError(f"{version} does not refuse a caller without a token")


def send(share: int) -> None:
    """Say how many callers in 100 reach `next`; the others reach `app`.

    Args:
        share: From 0 to 100.

    Raises:
        ReleaseError: The proxy did not take it.
    """
    split = {0: "* app;", 100: "* next;"}.get(share, f"{share}% next; * app;")
    # The cookie holds a random number, only while two releases answer.
    cookie = "" if share in (0, 100) else "release_group=$caller; Path=/; HttpOnly; SameSite=Lax"
    lines = [f"split_clients $caller $release {{ {split} }}\n"]
    lines.append(f'map $cookie_release_group $release_cookie {{ "" "{cookie}"; default ""; }}\n')
    SHARE_FILE.write_text("".join(lines), encoding="utf-8")
    compose("none", "up", "--detach", "--no-deps", "proxy")
    for left in reversed(range(10)):  # it may be starting
        try:
            compose("none", "exec", "-T", "proxy", "nginx", "-s", "reload")
            return
        except ReleaseError:
            if not left:
                raise
            time.sleep(0.5)


def ask_monitor(path: str) -> dict[str, Any]:
    """Ask the monitor.

    Args:
        path: The page of its API, with its query.

    Returns:
        The data it answers with.

    Raises:
        ReleaseError: It does not answer.
    """
    command = ["docker", "compose", "--project-directory", str(HOME), "port", "monitor", "9090"]
    environment = os.environ | {"APP_IMAGE": "none"}
    try:
        found = subprocess.run(
            command, env=environment, capture_output=True, text=True, check=True, timeout=30
        )
        address = f"http://{found.stdout.strip()}/api/v1/{path}"
        with urllib.request.urlopen(address, timeout=10) as answer:
            return dict(json.load(answer)["data"])
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        raise ReleaseError("the monitor does not answer, so nothing watches the service") from error


def raised_alerts(tried: str = "") -> list[dict[str, str]]:
    """Ask the monitor which alerts are raised.

    Args:
        tried: The version being tried, for the alerts on it; '' for those on the one in service.

    Returns:
        For each one its `name`, the `target` it guards, `since` when, the
        `value` read, and a `summary`.

    Raises:
        ReleaseError: The monitor does not answer.
    """
    return [
        {
            "name": str(alert["labels"]["alertname"]),
            "target": str(alert["labels"].get("target", "")),
            "since": str(alert.get("activeAt", ""))[:19] + "Z",
            "value": str(alert.get("value", "")),
            "summary": str(alert.get("annotations", {}).get("summary", "")),
        }
        for alert in ask_monitor("alerts")["alerts"]
        if alert.get("state") == "firing"
        and (alert["labels"].get("release") == "next") == bool(tried)
        and tried in ("", alert["labels"].get("version"))
    ]


def watch(version: str, share: int, minutes: int) -> None:
    """Give a part of the callers to `next`, and see whether it keeps the targets.

    Args:
        version: The version that runs as `next`.
        share: How many callers in 100 reach it.
        minutes: For how long.

    Raises:
        ReleaseError: It broke a target, or too few requests reached it to tell.
    """
    ask_monitor("alerts")  # before anyone is sent there
    print(f"{version} answers {share} callers in 100 for {minutes} min", flush=True)
    send(share)
    began, unwell = time.monotonic(), 0
    while (left := began + minutes * 60 - time.monotonic()) > 0:
        time.sleep(min(5, left))
        unwell = 0 if version_in(*ask("next", "/health")) == version else unwell + 1
        if unwell == 3:
            raise ReleaseError(f"{version} stopped being healthy")
        if broken := raised_alerts(version):
            raise ReleaseError(f"{version} broke a target: {broken[0]['summary']}")
    of_version = f'{{job="next", version="{version}"}}'
    count = f"sum(increase(http_requests_total{of_version}[{minutes * 60 + 60}s]))"
    found = ask_monitor("query?" + urllib.parse.urlencode({"query": count}))["result"]
    reached = round(float(found[0]["value"][1])) if found else 0
    if reached < FEWEST_REQUESTS:
        raise ReleaseError(
            f"about {reached} requests reached {version}, too few to judge it: "
            "watch for longer, give it a larger share, or deploy it without --share"
        )
    print(f"{version} kept the targets over about {reached} requests", flush=True)


def put_in_service(version: str, share: int = 0, minutes: int = 0) -> None:
    """Replace the version in service, or leave it there.

    Args:
        version: The version; its image is on this machine.
        share: How many callers in 100 try it first; 0 for none.
        minutes: How long they do.

    Raises:
        ReleaseError: The version is not in service, and the one before still is.
    """
    history = read_history()
    try:
        start("next", version)
        if share:
            watch(version, share, minutes)
        send(100)
        time.sleep(FORGET_SECONDS)
        start("app", version)
        send(0)
        time.sleep(FORGET_SECONDS)
        if running_version() != version:
            raise ReleaseError(f"{version} does not answer through the proxy")
    except ReleaseError:
        if history:
            print(f"{version} failed; {history[-1]} stays in service", flush=True)
            start("app", history[-1])
            send(0)
        else:
            compose(version, "stop", "app")
        raise
    finally:
        compose(version, "rm", "--stop", "--force", "next")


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
        shutil.rmtree(RECORDS / old, ignore_errors=True)


def deploy(version: str, archive: Path, share: int, minutes: int) -> None:
    """Put a new version in service, or keep the current one.

    Args:
        version: The version to deploy.
        archive: The image, as `docker save` wrote it, with its record beside it.
        share: How many callers in 100 try it first; 0 for none. The first deployment has none.
        minutes: How long they do.

    Raises:
        ReleaseError: The new version is not in service, and the one before still is.
    """
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", version):
        raise ReleaseError("a version holds letters, digits, dots, dashes and underscores")
    verify(version, archive)
    history = read_history()
    if share and not history:
        print("No version is in service yet, so this one starts with all callers", flush=True)
        share = 0
    subprocess.run(["docker", "load", "--input", str(archive)], check=True)
    (RECORDS / version).mkdir(parents=True, exist_ok=True)
    for name in RECORD_FILES:
        shutil.copyfile(archive.with_name(name), RECORDS / version / name)
    ensure_secrets()
    compose(version, "up", "--detach", "--wait", "db")
    # A migration that fails is undone by the database, and the old version still runs.
    compose(version, "run", "--rm", "--pull", "never", "migrate")
    # Started anew each time, so that it reads the rules that came with this version.
    compose(version, "up", "--detach", "--no-deps", "--force-recreate", "monitor")
    put_in_service(version, share, minutes)
    write_history([v for v in history if v != version] + [version])
    print(f"In service: {version}", flush=True)


def rollback() -> None:
    """Put the previous version back in service.

    Raises:
        ReleaseError: There is no previous version, or it did not start.
    """
    history = read_history()
    if len(history) < 2:
        raise ReleaseError("there is no previous version to go back to")
    put_in_service(history[-2])
    write_history(history[:-1])
    print(f"Rolled back from {history[-1]}. In service: {history[-2]}")


def stop_cleanly(number: int, _: object) -> None:
    """Turn a request to stop into an error, so that a release being tried is taken back.

    Args:
        number: The signal.
        _: Where the program was.

    Raises:
        ReleaseError: Always.
    """
    raise ReleaseError(f"stopped by {signal.Signals(number).name}")


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Deploy a version, or go back to the one before.")
    commands = parser.add_subparsers(dest="command", required=True)
    deploying = commands.add_parser("deploy", help="put a version in service")
    deploying.add_argument("version")
    deploying.add_argument(
        "--archive", type=Path, required=True, help="the image, with its record beside it"
    )
    deploying.add_argument(
        "--share", type=int, default=0, help="callers in 100 that try it first (default: none)"
    )
    deploying.add_argument("--watch", type=int, default=15, help="for how many minutes")
    commands.add_parser("rollback", help="go back to the previous version")
    commands.add_parser("status", help="say what is in service")
    commands.add_parser("alerts", help="print the alerts that are raised, as JSON")
    args = parser.parse_args()
    if args.command == "deploy" and not (0 <= args.share < 100 and 1 <= args.watch <= 720):
        parser.error("--share goes from 0 to 99, --watch from 1 to 720 minutes")
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, stop_cleanly)
    try:
        if args.command == "deploy":
            deploy(args.version, args.archive.resolve(), args.share, args.watch)
        elif args.command == "rollback":
            rollback()
        elif args.command == "alerts":
            version = running_version() if ENV_FILE.exists() else None
            try:
                alerts = raised_alerts()
            except ReleaseError as error:
                alerts = [{"name": "MonitorDown", "target": "", "since": "", "value": ""}]
                alerts[0]["summary"] = f"{str(error).capitalize()}."
            print(json.dumps({"version": version or "", "alerts": alerts}))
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
