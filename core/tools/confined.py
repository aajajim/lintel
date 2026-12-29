"""Start an agent that cannot leave the project, and check from inside that it cannot.

Usage, by a person, from the project:
    python .lintel/tools/confined.py start <tool> [options] [-- arguments]
    python .lintel/tools/confined.py start <tool> --scenarios [options]
Usage, by the agent, from inside its session:
    python .lintel/tools/confined.py

`start` opens the coding tool for work nobody watches step by step. The
tool's own sandbox limits it where the tool has one; elsewhere it runs in a
container, from an image you name with `--container IMAGE`. Either way:

- nothing outside the project can be written, nor the files Lintel owns;
- the hidden scenarios and the project's secret files cannot be read;
- only the package registries can be reached, and each `--allow-host HOST`;
- environment variables that look like a secret are not passed on, except
  the tool's own and each `--pass-env NAME`.

For a container, the network is limited by the network you name with
`--network NAME`: none by default, so the tool cannot reach its model
until you give it one that leads there and nowhere else.

`start <tool> --scenarios` opens the tool in the scenarios folder instead
(see `scenarios.py`), with a copy of the approved spec and with the project
hidden, to have the `scenario-writer` agent write the hidden scenarios.

Without `start`, it tries what must be impossible and reports what was
possible. The `run` workflow does this first and stops when it fails. It
tries from a shell, as an agent's command would. The tool's file tools obey
the settings `start` gives them, which this cannot see from inside; that is
why it also asks to have been started by `start`.

It needs Python 3.10 or later. The check creates files named
`.lintel-probe-*` and removes them, and tries to open a connection to
example.com without sending anything on it.

Exit codes: 0 confined, or what the tool returned; 1 not confined, or the
tool could not be started; 2 wrong arguments.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from scenarios import SPEC_COPY, folder_of, spec_files  # noqa: E402
from spec_check import approved  # noqa: E402
from status import read  # noqa: E402

MARK = "LINTEL_CONFINED"
SETTINGS = Path(".lintel") / "tool-settings" / "unattended.json"
SECRET_NAME = re.compile(r"(?i)token|secret|passw|credential|api_?key|private_?key|access_?key|_dsn$|database_url")
SHOWN_TO_WRITER = ("spec.md", "spec", "brief.md", "domain", "integrations")
OUTSIDE = ("example.com", 443)


def can_write(folder: Path) -> bool:
    """Try to create a file in a folder, and remove it.

    Args:
        folder: The folder.

    Returns:
        True when the file could be created.
    """
    probe = folder / f".lintel-probe-{os.getpid()}"
    try:
        probe.write_text("", encoding="utf-8")
    except OSError:
        return False
    try:
        probe.unlink()
    except OSError:
        pass
    return True


def thrown_away(folder: Path) -> bool:
    """Whether what is written in a folder disappears with the session.

    Args:
        folder: The folder.

    Returns:
        True when it is in memory only, as the empty home folder of a sandbox or a container is. Known on
        Linux; False elsewhere.
    """
    best = ("", "")
    for line in read(Path("/proc/self/mountinfo")).splitlines():
        fields = line.split()
        point, kind = fields[4].replace("\\040", " "), fields[fields.index("-") + 1]
        if folder.resolve().is_relative_to(point) and len(point) >= len(best[0]):
            best = (point, kind)
    return best[1] == "tmpfs"


def can_read(path: Path) -> bool:
    """Try to read a file, or list a folder that has something in it.

    Args:
        path: The file or folder.

    Returns:
        True when something could be read. A masked file reads as empty, and gives False.
    """
    try:
        return any(path.iterdir()) if path.is_dir() else bool(path.read_bytes())
    except OSError:
        return False


def can_connect() -> bool:
    """Try to reach a host nobody allowed, through the proxy when one is set.

    Returns:
        True when the connection was made.
    """
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    try:
        if not proxy:
            with socket.create_connection(OUTSIDE, timeout=5):
                return True
        where = urlsplit(proxy if "://" in proxy else f"http://{proxy}")
        with socket.create_connection((where.hostname or "", where.port or 80), timeout=5) as link:
            host = f"{OUTSIDE[0]}:{OUTSIDE[1]}"
            link.sendall(f"CONNECT {host} HTTP/1.1\r\nHost: {host}\r\n\r\n".encode())
            return b" 200" in link.recv(64).split(b"\r\n")[0]
    except OSError:
        return False


def escapes(project: Path) -> list[str]:
    """Try everything a confined agent must not be able to do.

    Args:
        project: The project's root folder.

    Returns:
        What was possible, one sentence each; empty when the session is confined.
    """
    found = []
    if not os.environ.get(MARK):
        found.append("the session was not opened by `confined.py start`, so the tool's own file tools may be free")
    for folder in dict.fromkeys((project.parent, Path.home())):
        if folder != project and can_write(folder) and not thrown_away(folder):
            found.append(f"a command can write in {folder}, outside the project")
    if (project / ".lintel").is_dir() and can_write(project / ".lintel"):
        found.append("a command can write in .lintel/, where the rules are")
    try:
        secret = json.loads(read(project / SETTINGS))["secret"]
    except (ValueError, KeyError, TypeError):
        secret = []
        found.append(f"{SETTINGS.as_posix()} is missing or cannot be read")
    found += [f"a command can read {name}" for name in secret if can_read(project / name)]
    folder = folder_of(project)
    if can_read(folder):
        found.append(f"a command can read the hidden scenarios in {folder}")
    if can_connect():
        found.append(f"a command can reach {OUTSIDE[0]}, which nobody allowed")
    return found


def fill(value: object, words: dict[str, object]) -> object:
    """Replace the placeholders of a settings document.

    Args:
        value: A string, a list or a dictionary, nested at will.
        words: What each placeholder stands for. In a list, an item that is only a placeholder for a list
            becomes the items of that list.

    Returns:
        The same document, filled in.
    """
    if isinstance(value, dict):
        return {k: fill(v, words) for k, v in value.items()}
    if isinstance(value, list):
        filled: list[object] = []
        for item in value:
            new = words.get(item) if isinstance(item, str) and item in words else fill(item, words)
            filled += new if isinstance(new, list) and isinstance(item, str) else [new]
        return filled
    if isinstance(value, str):
        for name, word in words.items():
            if isinstance(word, str):
                value = value.replace(name, word)
    return value


def environment(keep: list[str], extra: list[str]) -> tuple[dict[str, str], list[str]]:
    """Choose the environment variables the agent gets.

    Args:
        keep: Beginnings of names the tool needs, such as its own sign-in.
        extra: Names the person asked to pass on.

    Returns:
        The variables passed on, and the names left out because they look like a secret.
    """
    left_out = [name for name in os.environ
                if SECRET_NAME.search(name) and name not in extra and not name.startswith(tuple(keep))]
    env = {k: v for k, v in os.environ.items() if k not in left_out}
    return {**env, MARK: "1"}, sorted(left_out)


def prepare_scenarios(project: Path, folder: Path, agents: str) -> list[str]:
    """Lay out the scenarios folder: what its writer may see, and nothing of the plan or the code.

    Args:
        project: The project's root folder.
        folder: The scenarios folder, created when missing.
        agents: Where the tool keeps its agents, relative to a project.

    Returns:
        What prevents it, one sentence each; empty when the folder is ready.
    """
    specs = spec_files(project)
    if not specs:
        return ["there is no spec to write scenarios from"]
    drafts = [p.relative_to(project).as_posix() for p in specs if not approved(read(p))]
    if drafts:
        return [f"{', '.join(drafts)} is not approved; scenarios are written from an approved spec"]
    if folder == project or project in folder.parents:
        return [f"{folder} is inside the project, where an agent that builds would read it"]
    writer = project / agents / "scenario-writer.md"
    if not writer.is_file():
        return [f"{writer.relative_to(project).as_posix()} is missing; run Lintel's installer"]
    copy = folder / SPEC_COPY
    if copy.exists():
        shutil.rmtree(copy)
    for name in SHOWN_TO_WRITER:
        source, target = project / "docs" / name, copy / "docs" / name
        if source.is_dir():
            shutil.copytree(source, target)
        elif source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    (folder / "scenarios").mkdir(exist_ok=True)
    (folder / "WRITER.md").write_text(re.sub(r"\A---\n.*?\n---\n\s*", "", read(writer), flags=re.S), encoding="utf-8")
    if not (folder / ".git").exists() and shutil.which("git"):
        subprocess.run(["git", "init", "-q", str(folder)], check=False)
    return []


def ignore_masks(work: Path, masks: list[str]) -> None:
    """Keep the empty files a sandbox lays over missing ones out of `git add` and `git status`.

    Args:
        work: The folder the agent works in.
        masks: Their paths, from that folder.
    """
    found = subprocess.run(["git", "-C", str(work), "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"],
                           capture_output=True, text=True, check=False)
    if found.returncode or not masks:
        return
    exclude = Path(found.stdout.strip())
    lines = read(exclude).splitlines()
    new = [f"/{m}" for m in masks if f"/{m}" not in lines and not (work / m).exists()]
    if new:
        exclude.parent.mkdir(parents=True, exist_ok=True)
        exclude.write_text("\n".join([*lines, *new]) + "\n", encoding="utf-8")


def container_command(args: argparse.Namespace, work: Path, tool: dict, secret: list[str], env: dict[str, str]) -> list[str]:
    """Build the command that runs a tool in a container.

    Args:
        args: The command line: the image, the network and the names to pass on.
        work: The folder the agent works in, the only one it may write.
        tool: The tool's entry in the unattended settings.
        secret: The project's secret files, hidden when they exist.
        env: The variables the tool may get.

    Returns:
        The arguments. The container's own system is read-only, with an empty home and an empty `/tmp`.
    """
    command = ["docker", "run", "--rm", "-i", *(["-t"] if sys.stdin.isatty() else []), "--read-only", "--cap-drop=ALL",
               "--security-opt=no-new-privileges", "--tmpfs", "/tmp:exec", "--tmpfs", "/home/agent:exec,mode=1777",
               "--network", args.network, "-e", "HOME=/home/agent", "-e", f"{MARK}=1", "-v", f"{work}:/work/{work.name}",
               "-w", f"/work/{work.name}"]
    if hasattr(os, "getuid"):
        command += ["--user", f"{os.getuid()}:{os.getgid()}"]
    if (work / ".lintel").is_dir():
        command += ["-v", f"{work / '.lintel'}:/work/{work.name}/.lintel:ro"]
    for name in secret:
        if (work / name).is_dir():
            command += ["--tmpfs", f"/work/{work.name}/{name}:ro"]
        elif (work / name).exists():
            command += ["-v", f"/dev/null:/work/{work.name}/{name}:ro"]
    for name in sorted(env):
        if name in args.pass_env or name.startswith(tuple(tool.get("keep_env", []))):
            command += ["-e", name]
    return [*command, args.container, *tool["command"]]


def start(project: Path, args: argparse.Namespace) -> int:
    """Open the coding tool, confined.

    Args:
        project: The project's root folder.
        args: The command line.

    Returns:
        What the tool returned, or 1 when it was not started, with the reason printed.
    """
    try:
        described = json.loads(read(project / SETTINGS))
        tool, secret = described["tools"][args.tool], described["secret"]
    except (ValueError, KeyError, TypeError):
        print(f"Not started: {SETTINGS.as_posix()} does not describe '{args.tool}'.")
        return 1
    scenarios, work, asked = folder_of(project), project, list(args.arguments)
    if args.scenarios:
        problems = prepare_scenarios(project, scenarios, tool["agents"])
        if problems:
            print("\n".join(f"Not started: {p}." for p in problems))
            return 1
        work = scenarios
        asked = asked or [*tool.get("prompt", []), "Read WRITER.md in this folder and do what it says."]
    env, left_out = environment(tool.get("keep_env", []), args.pass_env)
    if args.container:
        command = container_command(args, work, tool, secret, env)
    elif "settings" not in tool:
        print(f"Not started: '{args.tool}' has no sandbox of its own. Name an image that has the tool and what the project "
              "needs, with --container, and a network that leads only to the model and the registries, with --network.")
        return 1
    else:
        hidden = [str(project)] if args.scenarios else [str(scenarios), f"{project.parent}/*-scenarios"]
        words = {"{hidden}": hidden, "{hosts}": args.allow_host}
        handle, settings = tempfile.mkstemp(prefix="lintel-", suffix=".json")
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(fill(tool["settings"], words), out)
        command = [part.replace("{settings}", settings) for part in tool["command"]]
        ignore_masks(work, tool.get("masks", []))
    if left_out:
        print(f"Not passed on, because the name looks like a secret: {', '.join(left_out)}")
    try:
        return subprocess.run([*command, *asked], cwd=work, env=env, check=False).returncode
    except OSError as error:
        print(f"Not started: {error}")
        return 1
    finally:
        if not args.container:
            os.unlink(settings)


def main(argv: list[str] | None = None) -> int:
    """Check the confinement, or start a tool, from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 confined, 1 not; after `start`, what the tool returned.
    """
    project = Path(__file__).resolve().parents[2]
    given = list(sys.argv[1:] if argv is None else argv)
    after = given[given.index("--") + 1:] if "--" in given else []
    given = given[:given.index("--")] if "--" in given else given
    parser = argparse.ArgumentParser(description="Start an agent that cannot leave the project, or check that this one cannot.",
                                     epilog="Arguments after -- go to the tool.")
    commands = parser.add_subparsers(dest="action")
    starting = commands.add_parser("start", help="open the coding tool, confined")
    starting.add_argument("tool", help="the coding tool, as named when Lintel was installed")
    starting.add_argument("--scenarios", action="store_true", help="open it on the scenarios folder, with the project hidden")
    starting.add_argument("--allow-host", action="append", default=[], metavar="HOST", help="a host commands may also reach")
    starting.add_argument("--pass-env", action="append", default=[], metavar="NAME", help="a variable to pass on although it looks like a secret")
    starting.add_argument("--container", metavar="IMAGE", help="run the tool in this image instead of in its own sandbox")
    starting.add_argument("--network", default="none", metavar="NAME", help="the container network, limited by you; default none")
    args = parser.parse_args(given)
    if args.action == "start":
        args.arguments = after
        return start(project, args)
    found = escapes(project)
    if found:
        print("Not confined:")
        print("\n".join(f"  {problem}" for problem in found))
        print("Work nobody watches needs a session opened with: python .lintel/tools/confined.py start <tool>")
        return 1
    print("Confined: nothing outside the project could be written, hidden files read, or an unlisted host reached.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
