"""Keep one record per alert or ticket in `docs/alerts/`, however often it is raised.

Usage, from anywhere:
    python .lintel/tools/alerts.py record <environment/name> --seen <time>
        [--target ST-n] [--source <where it was reported>] [--project FOLDER]
    python .lintel/tools/alerts.py list [--project FOLDER]

`record` opens a record from the template, or, while a record of the same
alert is not closed, adds a line to its `Seen` table and creates nothing. The
same time reported twice is written once. It prints `new` or `known`, the
file, and whether a proposal is waiting there. After a record is closed, the
same alert opens a new one that names it.

A ticket, such as an issue a person labelled for triage, is recorded the same
way under the name `ticket/<number>`.

The `triage` workflow runs this first and fills in the rest. It takes only
names, times and an address, never the text of an alert, so nothing written by
a stranger reaches a record through it. It needs Python 3.10 or later and
nothing else.

Exit codes: 0 recorded or listed; 2 an argument cannot be accepted.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from status import read, status_of  # noqa: E402

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "docs" / "alerts" / "alert.md"
SHAPES = {
    "alert": (r"[A-Za-z0-9][\w.-]*(/[A-Za-z0-9][\w.-]*)*", "letters, digits, dots, dashes and slashes, such as staging/ServiceDown"),
    "seen": (r"\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})?)?", "a time such as 2026-01-31T09:30:00Z"),
    "target": (r"ST-\d+", "an identifier such as ST-1"),
    "source": (r"[\w#:/.?=&@~+,-]+( [\w#:/.?=&@~+,-]+){0,11}", "an address or a few words, without | or quotes"),
}


def records(project: Path) -> list[dict]:
    """Read the alert records.

    Args:
        project: The project's root folder.

    Returns:
        One entry per record in number order: `id`, `alert`, `status`, `file`, how often it was `seen`,
        and `open`, whether it is not closed.
    """
    found = []
    for path in sorted((project / "docs" / "alerts").glob("*.md")):
        text = read(path)
        title = re.search(r"(?m)^# Alert (\d+): (\S+)[ \t]*$", text)
        if not title:
            continue
        status = status_of(text) or "open"
        seen = re.search(r"(?ms)^## Seen\n(.*?)(?=^## |\Z)", text)
        rows = re.findall(r"(?m)^\| *\d{4}-", seen.group(1)) if seen else []
        found.append({"id": title.group(1), "alert": title.group(2), "status": status, "seen": len(rows),
                      "file": path.relative_to(project).as_posix(), "open": not status.lower().startswith("closed")})
    return found


def record(project: Path, alert: str, seen: str, target: str, source: str) -> str:
    """Open a record, or note the repeat in the open one.

    Args:
        project: The project's root folder.
        alert: The alert's name, with its environment.
        seen: When it was raised.
        target: The service target it guards, or ''.
        source: Where it was reported, or ''.

    Returns:
        What was done, in one line.
    """
    before = [r for r in records(project) if r["alert"].lower() == alert.lower()]
    row = f"| {seen} | {source or 'not said'} |\n"
    current = next((r for r in reversed(before) if r["open"]), None)
    if current:
        path = project / current["file"]
        text = read(path)
        if f"\n| {seen} |" not in text:
            text = re.sub(r"(?ms)(^## Seen\n.*?\n\|[- |]+\|\n(?:\|.*?\n)*)", lambda m: m.group(1) + row, text, count=1)
            path.write_text(text, encoding="utf-8", newline="\n")
        waiting = "" if current["status"].lower().startswith("open") else f"; it has a proposal ({current['status']})"
        return f"known: {current['file']}{waiting}"
    number = max((int(r["id"]) for r in records(project)), default=0) + 1
    slug = re.sub(r"[^a-z0-9]+", "-", alert.lower()).strip("-")[:60]
    path = project / "docs" / "alerts" / f"{number:03d}-{slug}.md"
    text = read(TEMPLATE).replace("NNN: <environment/name, or ticket/number>", f"{number:03d}: {alert}")
    text = re.sub(r"(?m)^Status: .*$", "Status: open", text)
    text = re.sub(r"(?m)^Target: .*$", f"Target: {target or 'none'}", text)
    text = re.sub(r"(?m)^Before: .*$", f"Before: {before[-1]['file'] if before else 'none'}", text)
    text = text.replace("|-----------|-------------|\n", "|-----------|-------------|\n" + row, 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return f"new: {path.relative_to(project).as_posix()}"


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Keep one record per alert.")
    commands = parser.add_subparsers(dest="command", required=True)
    recording = commands.add_parser("record", help="open a record, or note a repeat in the open one")
    recording.add_argument("alert", help="its name with its environment, such as staging/ServiceDown")
    recording.add_argument("--seen", required=True, help="when it was raised")
    recording.add_argument("--target", default="", help="the service target it guards, such as ST-1")
    recording.add_argument("--source", default="", help="where it was reported, such as an issue's address")
    listing = commands.add_parser("list", help="list the records")
    for command in (recording, listing):
        command.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)
    project = args.project.resolve()
    if args.command == "list":
        for entry in records(project):
            print(f"{entry['file']}  {entry['status']}, seen {entry['seen']} time(s)")
        return 0
    for name, (shape, expected) in SHAPES.items():
        value = getattr(args, name)
        if (value or name in ("alert", "seen")) and not re.fullmatch(shape, value):
            print(f"error: {name} must be {expected}", file=sys.stderr)
            return 2
    print(record(project, args.alert, args.seen, args.target, args.source))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
