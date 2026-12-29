"""What differs from one machine to another: its commands, and a company's sources."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"  # there when the project has screens
BIN = BACKEND / ".venv" / ("Scripts" if os.name == "nt" else "bin")
POSTGRES = "docker.io/library/postgres:18-alpine"


def containers() -> str:
    """Name the command that runs containers here.

    Returns:
        What `CONTAINERS` says, or the first of docker and podman that is installed.
    """
    found = (name for name in ("docker", "podman") if shutil.which(name))
    return os.environ.get("CONTAINERS") or next(found, "docker")


def npm() -> str:
    """Name the command that installs and checks the screens.

    Returns:
        Its full name, because on Windows it is a script; `npm` when it is missing.
    """
    return shutil.which("npm") or "npm"


def company() -> dict[str, object]:
    """Read where images and packages come from.

    Returns:
        The content of `deploy/company.json`; empty in a project without one.
    """
    path = ROOT / "deploy" / "company.json"
    found: dict[str, object] = json.loads(path.read_text("utf-8")) if path.is_file() else {}
    return found


def setting(group: str, name: str, default: str = "") -> str:
    """Read one setting of `deploy/company.json`.

    Args:
        group: The group it is in.
        name: Its name there.
        default: The answer when it is empty or absent.

    Returns:
        The setting.
    """
    values = company().get(group)
    return str(values.get(name) or default) if isinstance(values, dict) else default
