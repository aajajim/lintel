"""The project's one check command.

Usage:
    python3 tools/check.py          every check that needs no network
    python3 tools/check.py --full   those, then the ones that need it (CI runs this)

Independent checks run at the same time; each prints its output only when it
fails. Install what they need first: `uv sync --directory backend`. The tests
need Docker, for a throwaway PostgreSQL, and so does the check of the alerts.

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

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
BIN = BACKEND / ".venv" / "bin"
LINTEL = ROOT / ".lintel" / "tools"

ALERT_TESTS = ["test", "rules", "/deploy/alerts.test.yml"]

Check = tuple[str, list[str], Path]


def offline_checks() -> list[Check]:
    """List the checks that need no network, the tests aside.

    Returns:
        For each check its name, its command and the folder it runs in.
    """
    code = ["backend", "tools", "deploy"]
    files = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\0")
    # These hold only hashes and signatures; Lintel's own files are verified by check.py.
    hashes = ("backend/uv.lock", "docs/compliance/builds/")
    scanned = [
        f for f in files if f and (ROOT / f).is_file() and not f.startswith((".lintel/", *hashes))
    ]
    python = sys.executable
    compose = (ROOT / "deploy" / "compose.yaml").read_text(encoding="utf-8")
    monitor = re.findall(r"image: (prom/prometheus:\S+)", compose)[0]
    rules = ["docker", "run", "--rm", "--network", "none", "--volume", f"{ROOT}/deploy:/deploy:ro"]
    return [
        ("alerts", [*rules, "--entrypoint", "promtool", monitor, *ALERT_TESTS], ROOT),
        ("lint", [f"{BIN}/ruff", "check", *code], ROOT),
        ("format", [f"{BIN}/ruff", "format", "--check", *code], ROOT),
        ("types", [f"{BIN}/mypy"], BACKEND),
        (
            "types of tools",
            [f"{BIN}/mypy", "--strict", "--cache-dir=/dev/null", "../tools", "../deploy"],
            BACKEND,
        ),
        ("layers", [f"{BIN}/lint-imports"], BACKEND),
        ("docstrings", [python, f"{LINTEL}/py_docs.py", "app", "../tools", "../deploy"], BACKEND),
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
        passed, output = False, f"{command[0]} is missing; run: uv sync --directory backend\n"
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
