"""Install what the checks need, from where the company says.

Usage:
    python3 tools/install.py

It installs exactly the locked packages, each checked by its hash. With a
mirror in `deploy/company.json` they come from there and from nowhere else.
Run it again after a change of `uv.lock` or `package-lock.json`.

It needs `uv` and `npm`. Exit codes: 0 installed; 1 a command failed.
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from machine import BACKEND, BIN, FRONTEND, npm, setting


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Install the locked packages the checks need.")
    parser.parse_args()
    mirror, registry = setting("packages", "python"), setting("packages", "npm")
    with tempfile.TemporaryDirectory() as folder:
        listing = str(Path(folder) / "packages.txt")
        service = [["uv", "sync", "--locked"]]
        if mirror:
            # The lock file names the public addresses; the list does not.
            service = [
                ["uv", "export", "--frozen", "--quiet", "--output-file", listing],
                ["uv", "venv", "--allow-existing", "--default-index", mirror, ".venv"],
                ["uv", "pip", "sync", "--python", str(BIN / "python"), "--require-hashes"]
                + ["--index-url", mirror, listing],
            ]
        screens = [npm(), "ci", "--no-audit", "--no-fund"]
        screens += ["--registry", registry] if registry else []
        for command, where in [*((each, BACKEND) for each in service), (screens, FRONTEND)]:
            try:
                if subprocess.run(command, cwd=where, check=False).returncode != 0:
                    print(f"FAILED: {' '.join(command)}")
                    return 1
            except FileNotFoundError:
                print(f"{command[0]} is missing; README.md says how to install it")
                return 1
    print("Installed. Next: python3 tools/check.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
