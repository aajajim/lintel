"""Run the hidden scenarios, and say only which acceptance criteria fail.

Usage, from a shell that can read the scenarios folder (yours, or CI; not a
confined agent's):
    python .lintel/tools/scenarios.py [project] [--from FOLDER] [--detail]

Scenarios are checks written from the approved spec by an agent that saw
neither the plan nor the code. They live outside the project, so the agent
that builds cannot fit the code to them. The folder is, in this order:

- `--from FOLDER`;
- the environment variable `LINTEL_SCENARIOS`;
- `<project folder>-scenarios`, beside the project.

It is meant to be a repository of its own. It holds `scenarios.json`, with
the command that runs one scenario:

    {"run": ["{project}/.venv/bin/python", "{file}"]}

and one file per scenario under `scenarios/`, named after its criterion:
`AC-7-cancel-twice.py`, `AC-7-late.py`. `{file}` stands for the scenario and
`{project}` for the project; the second is also in the environment variable
`SCENARIO_PROJECT`. A scenario passes when its command exits with 0.

The output names each criterion as passed or failed, never the scenario or
what it printed: this output may be shown to whoever builds. `--detail`
adds the rest, for the person who judges whether the code or the scenario
is wrong. Criteria without a scenario, and those reworded since the
scenarios were written, are listed too.

It needs Python 3.10 or later. It writes nothing in the project; a scenario
runs in the scenarios folder.

Exit codes: 0 every scenario passed; 1 at least one criterion failed; 3 no
scenario could be run, with the reason.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from docs_check import without_code_blocks  # noqa: E402
from status import AC, read  # noqa: E402

LOCATION = "LINTEL_SCENARIOS"
SPEC_COPY = "from-the-spec"
TIME_LIMIT = 300


def folder_of(project: Path, asked: str | None = None) -> Path:
    """Decide where the scenarios of a project are kept.

    Args:
        project: The project's root folder; a second working tree of it gives the same answer.
        asked: The folder given on the command line, if any.

    Returns:
        The folder's absolute path, whether or not it exists.
    """
    chosen = asked or os.environ.get(LOCATION)
    if chosen:
        return Path(chosen).expanduser().resolve()
    main = project
    try:
        found = subprocess.run(["git", "-C", str(project), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                               capture_output=True, text=True, timeout=30)
        if found.returncode == 0 and Path(found.stdout.strip()).name == ".git":
            main = Path(found.stdout.strip()).parent
    except (OSError, subprocess.SubprocessError):
        pass
    main = main.resolve()
    return main.with_name(main.name + "-scenarios")


def spec_files(root: Path) -> list[Path]:
    """List the files that define criteria.

    Args:
        root: A folder that holds `docs/`, or a copy of it.

    Returns:
        `docs/spec.md` and the files of `docs/spec/`, those that exist.
    """
    docs = root / "docs"
    return [p for p in [docs / "spec.md", *sorted((docs / "spec").glob("*.md"))] if p.is_file()]


def wording(root: Path) -> dict[str, str]:
    """Read the words of every criterion in force.

    Args:
        root: A folder that holds `docs/`, or a copy of it.

    Returns:
        Each criterion's identifier with its text in one line, without `Proved by:`. A criterion marked
        removed is left out.
    """
    words: dict[str, str] = {}
    for path in spec_files(root):
        current = None
        for line in without_code_blocks(read(path)).split("\n"):
            start = re.match(rf"\s*[-*]\s*\**({AC})\**\s*[:.]\s*(.*)", line)
            if start:
                current = start.group(1) if "<condition>" not in line else None
                if current:
                    words[current] = start.group(2).strip()
            elif not line.strip() or re.match(r"#|\s*[-*]\s|\s*Proved by:", line):
                current = None
            elif current:
                words[current] += " " + line.strip()
    return {k: v for k, v in words.items() if not re.search(r"(?i)\bremoved by change\b", v)}


def find_scenarios(folder: Path) -> dict[str, list[Path]]:
    """Group the scenario files by the criterion in their name.

    Args:
        folder: The scenarios folder.

    Returns:
        Each criterion's identifier with its files. A file whose name starts with no identifier is a
        helper, and is left out.
    """
    found: dict[str, list[Path]] = {}
    for path in sorted((folder / "scenarios").rglob("*")):
        match = re.match(rf"({AC})(?!\d)", path.name)
        if match and path.is_file() and "__pycache__" not in path.parts:
            found.setdefault(match.group(1), []).append(path)
    return found


def run_one(command: list[str], scenario: Path, folder: Path, project: Path) -> tuple[bool, str]:
    """Run one scenario.

    Args:
        command: The command of `scenarios.json`, with its placeholders.
        scenario: The scenario's file.
        folder: The scenarios folder, where the command runs.
        project: The project's root folder.

    Returns:
        Whether it passed, and what it printed or why it could not run.
    """
    filled = [part.replace("{file}", str(scenario)).replace("{project}", str(project)) for part in command]
    env = {**os.environ, "SCENARIO_PROJECT": str(project), "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(filled, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                              timeout=TIME_LIMIT)
    except (OSError, subprocess.SubprocessError) as error:
        return False, str(error)
    return done.returncode == 0, done.stdout


def in_order(criteria: set[str]) -> list[str]:
    """Sort identifiers the way a person counts.

    Args:
        criteria: The identifiers.

    Returns:
        The same, `AC-2` before `AC-10`.
    """
    return sorted(criteria, key=lambda c: (c.rpartition("-")[0], int(c.rpartition("-")[2])))


def main(argv: list[str] | None = None) -> int:
    """Run every scenario from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 all passed, 1 a criterion failed, 3 nothing could be run.
    """
    parser = argparse.ArgumentParser(description="Run the hidden scenarios and name the criteria that fail.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--from", dest="folder", help=f"the scenarios folder; default ${LOCATION}, or <project>-scenarios beside it")
    parser.add_argument("--detail", action="store_true", help="also show the scenarios and their output; not for whoever builds")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    folder = folder_of(project, args.folder)
    try:
        described = json.loads((folder / "scenarios.json").read_text(encoding="utf-8"))
    except OSError:
        print("Hidden scenarios not run: the scenarios folder is missing, or cannot be read from here. A confined agent "
              "is not meant to read it: run this from your own shell or in CI.")
        return 3
    except ValueError:
        described = None
    command = described.get("run") if isinstance(described, dict) else None
    if not isinstance(command, list) or not all(isinstance(part, str) for part in command) or "{file}" not in " ".join(command):
        print("Hidden scenarios not run: scenarios.json needs \"run\", a list of words with {file} in it.")
        return 3
    found = find_scenarios(folder)
    words, before = wording(project), wording(folder / SPEC_COPY)
    current = {c: files for c, files in found.items() if c in words}
    if not current:
        print("Hidden scenarios not run: there is none for a criterion in force.")
        return 3
    failed = []
    for criterion in in_order(set(current)):
        results = [(path, *run_one(command, path, folder, project)) for path in current[criterion]]
        passed = all(ok for _, ok, _ in results)
        print(f"{criterion}: {'passed' if passed else 'FAILED'}")
        failed += [] if passed else [criterion]
        if args.detail:
            for path, ok, output in results:
                print(f"  {path.relative_to(folder).as_posix()}: {'passed' if ok else 'FAILED'}")
                print("".join(f"    {line}\n" for line in ([] if ok else output.splitlines()[-30:])), end="")
    reworded = {c for c in current if c in before and before[c] != words[c]}
    for label, some in (("Without a scenario", set(words) - set(current)), ("Reworded since its scenario was written", reworded)):
        if some:
            print(f"{label}: {', '.join(in_order(some))}")
    print(f"Hidden scenarios: {len(current) - len(failed)} of {len(current)} criteria passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
