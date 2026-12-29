"""Run the application from the source, with a throwaway database.

Usage:
    PORT=8001 python3 tools/run.py

The port comes from `PORT` (8000 by default), so each git worktree can run its
own instance. The logs go to `var/log/app.log` too. The token is printed at the
start. Stop with Ctrl+C; the data goes with the database.
"""

from __future__ import annotations

import os
import secrets
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from database import database

BACKEND = Path(__file__).resolve().parent.parent / "backend"
BIN = BACKEND / ".venv" / "bin"


def main() -> int:
    """Start the database, migrate it, and serve until interrupted.

    Returns:
        The exit code.
    """
    port, token = os.environ.get("PORT", "8000"), secrets.token_hex(24)
    with database() as settings:
        owner = settings["TEST_DATABASE_URL"]
        host = urlsplit(owner).netloc.rsplit("@", 1)[1]
        environment = os.environ | {
            "MIGRATION_DATABASE_URL": owner,
            "DATABASE_URL": f"postgresql+psycopg://app:{settings['TEST_APP_DB_PASSWORD']}@{host}/app",
            "API_TOKEN": token,
            "LOG_DIR": str(BACKEND.parent / "var" / "log"),
        }
        subprocess.run(
            [f"{BIN}/alembic", "upgrade", "head"], cwd=BACKEND, env=environment, check=True
        )
        print(f'curl -H "Authorization: Bearer {token}" http://127.0.0.1:{port}/items', flush=True)
        serve = [f"{BIN}/uvicorn", "--factory", "app.main:start", "--port", port, "--no-access-log"]
        try:
            return subprocess.run(serve, cwd=BACKEND, env=environment, check=False).returncode
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
