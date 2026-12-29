"""Say what this machine still lacks to work on the project.

Usage, from anywhere:
    python .lintel/tools/ready.py [project]

It checks Python, git and your name in it, the commands the installed
profiles and the coding tool need (listed in `.lintel/manifest.json`), and
what `docs/setup.md` names when the project has it: the container command,
and the package mirror. It asks the repository `origin` for an answer. It
installs nothing, changes nothing, and sends no password: git and the
commands use what they already have.

What it cannot see: whether the coding tool reaches its model, and what you
may do on the platform the project is deployed to. It names both.

It needs Python 3.10 or later and nothing else.

Exit codes: 0 nothing is missing; 1 something is, each with what to do.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from status import read, table_rows  # noqa: E402

TIME_LIMIT = 30


def ask(command: str, *args: str, cwd: Path | None = None) -> tuple[int, str]:
    """Run a command that only reads, with nobody to answer a question.

    Args:
        command: The command's name, looked up on the path.
        *args: Its arguments.
        cwd: Where to run it.

    Returns:
        Its exit code and what it printed; 127 when there is no such command, 124 when it took too long.
    """
    found = shutil.which(command)  # the full name: on Windows some commands are scripts
    if found is None:
        return 127, ""
    try:
        done = subprocess.run([found, *args], cwd=cwd, capture_output=True, text=True, errors="replace", timeout=TIME_LIMIT,
                              stdin=subprocess.DEVNULL, env=os.environ | {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"})
    except subprocess.TimeoutExpired:
        return 124, f"no answer after {TIME_LIMIT} seconds"
    except OSError as error:
        return 126, str(error)
    return done.returncode, (done.stdout + done.stderr).strip()


def last_line(text: str) -> str:
    """Give the last line of a message, where commands put the reason.

    Args:
        text: What a command printed.

    Returns:
        The line, or '' when there is none.
    """
    return text.splitlines()[-1].strip() if text else ""


def answers(project: Path) -> dict[str, str]:
    """Read `docs/setup.md`.

    Args:
        project: The project's root folder.

    Returns:
        Each choice and its answer; empty when the project has no such file.
    """
    return {row[0]: row[1] for row in table_rows(read(project / "docs" / "setup.md")) if len(row) > 1 and row[1]}


def web_address(answer: str) -> str:
    """Find the web address in an answer.

    Args:
        answer: What the person wrote.

    Returns:
        The address, or '' when there is none.
    """
    return next((word for word in answer.split() if word.startswith(("https://", "http://"))), "")


def check_basics(project: Path) -> list[tuple[str, str, str]]:
    """Check Python, git, and the repository.

    Args:
        project: The project's root folder.

    Returns:
        For each thing: `ok`, `missing` or `look`, what it is, and what to do or what was seen.
    """
    version = ".".join(map(str, sys.version_info[:3]))
    found = [("ok" if sys.version_info >= (3, 10) else "missing", "Python 3.10 or later", f"this is {version}")]
    if shutil.which("git") is None:
        return [*found, ("missing", "git", "install it, and open a new terminal")]
    found.append(("ok", "git", ""))
    for key in ("user.name", "user.email"):
        if not ask("git", "config", key, cwd=project)[1]:
            found.append(("missing", f"git {key}", f'git config --global {key} "..."'))
    if ask("git", "remote", "get-url", "origin", cwd=project)[0] == 0:
        code, said = ask("git", "ls-remote", "--heads", "origin", cwd=project)
        found.append(("ok", "the repository origin", "it answers") if code == 0 else
                     ("missing", "the repository origin", f"git cannot read it: {last_line(said)}"))
    else:
        found.append(("look", "the repository origin", "none yet: create it on your code host, then git remote add origin <address>"))
    return found


def check_mirror(address: str, needs: list[dict]) -> list[tuple[str, str, str]]:
    """Check that packages can come from the mirror, and that the commands use it.

    Args:
        address: The mirror's address.
        needs: What the profiles need, some with the arguments that make the command say where packages come from.

    Returns:
        As `check_basics`.
    """
    name = f"the package mirror {urlsplit(address).hostname}"
    try:
        with urllib.request.urlopen(urllib.request.Request(address, method="HEAD"), timeout=TIME_LIMIT):
            found = [("ok", name, "it answers")]
    except urllib.error.HTTPError as error:
        found = [("ok", name, f"it answers (with {error.code}: it may want you to sign in)")]
    except (OSError, ValueError) as error:
        found = [("missing", name, f"no answer: {getattr(error, 'reason', error)}")]
    for need in needs:
        if need.get("mirror") and shutil.which(need["command"]):
            used = urlsplit(web_address(ask(need["command"], *need["mirror"])[1])).hostname
            if used != urlsplit(address).hostname:
                found.append(("missing", f"{need['command']} using the mirror", f"it takes packages from {used or 'its default'}"))
    return found


def check_needs(needs: list[dict]) -> list[tuple[str, str, str]]:
    """Check the commands the project needs.

    Args:
        needs: Each with `command`, `for`, and perhaps `extension`, which does as well in the editor.

    Returns:
        As `check_basics`.
    """
    found = []
    code, listed = ask("code", "--list-extensions") if any(n.get("extension") for n in needs) else (127, "")
    for need in needs:
        command, reason = need["command"], f"for {need['for']}"
        if shutil.which(command):
            found.append(("ok", command, reason))
        elif not need.get("extension"):
            found.append(("missing", command, f"{reason}: install it, and open a new terminal"))
        elif need["extension"] in listed.lower().split():
            found.append(("ok", f"{need['extension']} in the editor", reason))
        elif code:
            found.append(("look", command, f"{reason}: not on the path, and the editor's extensions could not be listed"))
        else:
            found.append(("missing", command, f"{reason}: install it, or the extension {need['extension']}"))
    return found


def examine(project: Path) -> list[tuple[str, str, str]]:
    """Check everything this script can.

    Args:
        project: The project's root folder.

    Returns:
        As `check_basics`.
    """
    try:
        needs = json.loads(read(project / ".lintel" / "manifest.json") or "{}").get("needs", [])
    except json.JSONDecodeError:
        needs = []
    setup = answers(project)
    found = check_basics(project) + check_needs(needs)
    container = setup.get("Containers on this machine", "").split(" ")[0].lower()
    if container and container != "none":
        code, said = ask(container, "info")
        found.append(("ok", container, "it runs") if code == 0 else
                     ("missing", container, "install it" if code == 127 else f"it is installed but does not run: {last_line(said)}"))
    mirror = web_address(setup.get("Package mirror", ""))
    if mirror:
        found += check_mirror(mirror, needs)
    found.append(("look", "the coding tool and its model", "open it in the project and ask it anything"))
    hosting = setup.get("Hosting", "")
    if hosting and hosting.lower() != "not decided":
        found.append(("look", f"your access to {hosting}", "sign in, and see that you may deploy a test application"))
    return found


def main(argv: list[str] | None = None) -> int:
    """Run the check from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 nothing is missing, 1 something is.
    """
    parser = argparse.ArgumentParser(description="Say what this machine still lacks to work on the project.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)
    found = examine(args.project.resolve())
    words = {"ok": "ok       ", "missing": "MISSING  ", "look": "look     "}
    for state, what, detail in found:
        print(f"{words[state]}{what}{': ' + detail if detail else ''}")
    missing = sum(state == "missing" for state, _, _ in found)
    print(f"\n{missing} thing(s) missing." if missing else "\nNothing is missing. Lines marked `look` are yours to see.")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
