"""The project's one check command.

Usage:
    python3 tools/check.py          every check that needs no network
    python3 tools/check.py --full   those, then the ones that need it (CI runs this)

Independent checks run at the same time; each prints its output only when it
fails. Install what they need first; README.md says how. The tests need Docker
or Podman, for a throwaway PostgreSQL, and so does the check of the alerts.
The screens are checked when the project has a `frontend/`.

Exit codes: 0 every check passed; 1 at least one failed.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from database import database
from machine import BACKEND, BIN, FRONTEND, ROOT, company, containers, npm

LINTEL = ROOT / ".lintel" / "tools"

ALERT_TESTS = ["test", "rules", "/deploy/alerts.test.yml"]

Check = tuple[str, list[str], Path]


def alert_checks() -> list[Check]:
    """List the check of the alert rules, when the project has some.

    Returns:
        For each check its name, its command and the folder it runs in.
    """
    if not (ROOT / "deploy" / "alerts.test.yml").is_file():
        return []
    compose = (ROOT / "deploy" / "compose.yaml").read_text(encoding="utf-8")
    monitor = re.findall(r"image: (prom/prometheus:\S+)", compose)[0]
    rules = [containers(), "run", "--rm", "--network", "none", "--volume"]
    rules += [f"{ROOT}/deploy:/deploy:ro", "--entrypoint", "promtool", f"docker.io/{monitor}"]
    return [("alerts", [*rules, *ALERT_TESTS], ROOT)]


def screen_checks() -> list[Check]:
    """List the checks of the screens, when the project has some.

    Returns:
        For each check its name, its command and the folder it runs in.
    """
    if not FRONTEND.is_dir():
        return []
    checks = {
        "screens: build and types": "build",
        "screens: tests": "test",
        "screens: lint and layers": "lint",
        "screens: styles": "style",
        "screens: format": "format",
        "screens: types match the service": "api:check",
    }
    return [(name, [npm(), "run", "--silent", script], FRONTEND) for name, script in checks.items()]


def offline_checks() -> list[Check]:
    """List the checks that need no network, the tests aside.

    Returns:
        For each check its name, its command and the folder it runs in.
    """
    scripts = [f"../{name}" for name in ("tools", "deploy") if list((ROOT / name).glob("*.py"))]
    code = ["backend", *(name.removeprefix("../") for name in scripts)]
    files = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\0")
    # These hold only hashes and signatures; Lintel's own files are verified by check.py.
    hashes = ("backend/uv.lock", "frontend/package-lock.json", "docs/compliance/builds/")
    scanned = [
        f for f in files if f and (ROOT / f).is_file() and not f.startswith((".lintel/", *hashes))
    ]
    python = sys.executable
    return [
        *alert_checks(),
        *screen_checks(),
        ("lint", [f"{BIN}/ruff", "check", *code], ROOT),
        ("format", [f"{BIN}/ruff", "format", "--check", *code], ROOT),
        ("types", [f"{BIN}/mypy"], BACKEND),
        (
            "types of tools",
            [f"{BIN}/mypy", "--strict", "--cache-dir=/dev/null", *scripts],
            BACKEND,
        ),
        ("layers", [f"{BIN}/lint-imports"], BACKEND),
        ("docstrings", [python, f"{LINTEL}/py_docs.py", "app", *scripts], BACKEND),
        ("secrets", [f"{BIN}/detect-secrets-hook", *scanned], ROOT),
        ("framework files", [python, f"{LINTEL}/check.py"], ROOT),
        ("documents", [python, f"{LINTEL}/docs_check.py"], ROOT),
        ("spec, plans and tests agree", [python, f"{LINTEL}/spec_check.py"], ROOT),
        ("tests not weakened", [python, f"{LINTEL}/test_guard.py"], ROOT),
    ]


def run(check: Check, extra: dict[str, str] | None = None) -> bool:
    """Run one check and print its result.

    Args:
        check: The check.
        extra: Environment variables to add.

    Returns:
        True when it passed.
    """
    name, command, folder = check
    began = time.monotonic()
    try:
        done = subprocess.run(
            command,
            cwd=folder,
            env=os.environ | (extra or {}),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        passed, output = done.returncode == 0, done.stdout
    except FileNotFoundError:
        passed, output = False, f"{command[0]} is missing; README.md says what to install\n"
    result = f"{'ok    ' if passed else 'FAILED'} {name} ({time.monotonic() - began:.1f}s)\n"
    # One write, so that checks finishing together do not mix their lines.
    sys.stdout.write(result if passed else result + output)
    sys.stdout.flush()
    return passed


def run_tests() -> bool:
    """Run the tests against a throwaway database.

    Returns:
        True when they passed.
    """
    try:
        with database() as settings:
            return run(("tests", [f"{BIN}/pytest"], BACKEND), settings)
    except RuntimeError as error:
        print(f"FAILED tests: {error}", flush=True)
        return False


def run_audit() -> bool:
    """Look every locked dependency up in the vulnerability database.

    Returns:
        True when none has a known vulnerability.
    """
    if company().get("audit", True) is False:
        print("left to the company's own scan: dependency audit")
        return True
    screens = [npm(), "audit", "--omit=dev", "--audit-level=high"]
    if FRONTEND.is_dir() and not run(("dependency audit of the screens", screens, FRONTEND)):
        return False
    with tempfile.TemporaryDirectory() as folder:
        listing = str(Path(folder) / "requirements.txt")
        export = ["uv", "export", "--locked", "--quiet", "--output-file", listing]
        audit = [f"{BIN}/pip-audit", "--requirement", listing, "--disable-pip", "--require-hashes"]
        return run(("lock file", export, BACKEND)) and run(("dependency audit", audit, BACKEND))


def networked_checks() -> list[Check]:
    """List what a profile adds to `--full`, the audit aside.

    Returns:
        For each check its name, its command and the folder it runs in.
    """
    records = LINTEL / "build_records.py"  # there with the profile rigor/regulated
    return [("build records", [sys.executable, str(records)], ROOT)] if records.is_file() else []


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Run the project's checks.")
    parser.add_argument("--full", action="store_true", help="add the checks that need the network")
    full = parser.parse_args().full
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        waiting = [pool.submit(run_tests)]
        waiting += [pool.submit(run, check) for check in offline_checks()]
        if full:
            waiting.append(pool.submit(run_audit))
            waiting += [pool.submit(run, check) for check in networked_checks()]
        results = [each.result() for each in waiting]
    if not full:
        print("left to --full: dependency audit")
    print("All checks passed." if all(results) else f"{results.count(False)} check(s) failed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
