"""Add up what each plan cost, from the sessions the coding tool kept on this machine.

Usage, from anywhere:
    python .lintel/tools/cost.py [project]            print it per plan
    python .lintel/tools/cost.py [project] --write    also write it in each plan, as its `Cost:` line

A session, its subagents included, belongs to the plan whose file it names
most often; one that names none is counted under `no plan`. The figures are
the tokens the tool recorded: `in` is what the model read, with the share that
came from its cache, which costs a fraction; `out` is what it wrote. An amount
of money appears only when the tool recorded one: this script knows no prices.

Run it on the machine where the plan was built, since sessions stay there. The
line in the plan is what others see, and what `status.py` shows. A line that
counts more sessions than this machine knows is left alone. Sessions run in a
container are gone with it and are not counted.

Where each tool keeps its sessions is in `.lintel/tool-settings/sessions.json`.
It reads them and sends nothing anywhere. It needs Python 3.10 or later and
nothing else.

Exit codes: 0 done; 2 no session of this project was found.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from collections import Counter
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

PLAN = re.compile(r"docs[/\\]+plans[/\\]+(\d+)-")
LINE = re.compile(r"(?m)^Cost: (\d+) session.*\n")


@dataclass
class Use:
    """What one session, or several, used.

    Attributes:
        sessions: How many sessions are counted.
        fresh: Tokens read that were not in the cache.
        cached: Tokens read from the cache.
        written: Tokens written, reasoning included.
        money: What the tool says it cost, in dollars; 0 when it does not say.
        plans: How often each plan's file is named.
    """

    sessions: int = 0
    fresh: int = 0
    cached: int = 0
    written: int = 0
    money: float = 0.0
    plans: Counter[int] = field(default_factory=Counter)

    def add(self, other: Use) -> None:
        """Add another use to this one.

        Args:
            other: What to add.
        """
        self.sessions += other.sessions
        self.fresh += other.fresh
        self.cached += other.cached
        self.written += other.written
        self.money += other.money
        self.plans += other.plans

    def __str__(self) -> str:
        read = self.fresh + self.cached
        share = f" ({round(100 * self.cached / read)}% from cache)" if read else ""
        money = f", ${self.money:.2f}" if self.money else ""
        return f"{self.sessions} session{'s' if self.sessions != 1 else ''}, {read:,} tokens in{share}, {self.written:,} out{money}"


def from_lines(folder: Path, project: Path) -> Iterator[Use]:
    """Read a tool that keeps one file of JSON lines per session, in a folder named after the project.

    Args:
        folder: Where the tool keeps the projects' folders.
        project: The project's root folder.

    Yields:
        What each session used, the files of its subagents included.
    """
    name = re.sub(r"[^A-Za-z0-9]", "-", str(project))
    sessions: dict[str, list[Path]] = {}
    for own in sorted(folder.glob(f"{name}*")):
        # Worktrees inside the project have folders of their own; a sibling with a longer name is not ours.
        if own.name != name and not own.name.startswith(f"{name}--worktrees-"):
            continue
        for path in own.rglob("*.jsonl"):
            top = path.relative_to(own).parts[0]
            sessions.setdefault(f"{own.name}/{top.removesuffix('.jsonl')}", []).append(path)
    for paths in sessions.values():
        use, messages = Use(sessions=1), {}
        for path in paths:
            with path.open(encoding="utf-8", errors="replace") as lines:
                for line in lines:
                    use.plans.update(int(n) for n in PLAN.findall(line) if int(n))
                    if '"usage"' not in line:
                        continue
                    try:
                        message = json.loads(line).get("message")
                    except (ValueError, AttributeError):
                        continue
                    # One message is written on several lines, each with the use so far.
                    if isinstance(message, dict) and isinstance(message.get("usage"), dict) and message.get("id"):
                        messages[message["id"]] = message["usage"]
        for used in messages.values():
            use.fresh += (used.get("input_tokens") or 0) + (used.get("cache_creation_input_tokens") or 0)
            use.cached += used.get("cache_read_input_tokens") or 0
            use.written += used.get("output_tokens") or 0
        if messages:
            yield use


def from_database(file: Path, project: Path) -> Iterator[Use]:
    """Read a tool that keeps its sessions in an SQLite database.

    Args:
        file: The database.
        project: The project's root folder.

    Yields:
        What each session used, its subagents included.
    """
    if not file.is_file():
        return
    with closing(sqlite3.connect(f"{file.as_uri()}?mode=ro", uri=True)) as database:
        rows = database.execute("select id, parent_id, directory, cost, tokens_input, tokens_output, tokens_reasoning, "
                                "tokens_cache_read, tokens_cache_write from session").fetchall()
        parents = {row[0]: row[1] for row in rows}
        sessions: dict[str, Use] = {}
        for ident, _, folder, money, fresh, written, reasoning, cached, stored in rows:
            if Path(folder) != project and project not in Path(folder).parents:
                continue
            top = ident
            while parents.get(top):
                top = parents[top]
            use = sessions.setdefault(top, Use(sessions=1))
            use.add(Use(0, fresh + stored, cached, written + reasoning, money))
            for (data,) in database.execute("select data from part where session_id = ? and data like '%plans%'", (ident,)):
                use.plans.update(int(n) for n in PLAN.findall(data) if int(n))
        yield from sessions.values()


def per_plan(project: Path, places: dict[str, dict]) -> dict[int, Use]:
    """Add up the sessions of a project by plan.

    Args:
        project: The project's root folder.
        places: For each tool, the `kind` of store, its `path` in the home folder, and the environment
            `variable` that moves it, with the `below` that is left of the path then.

    Returns:
        The use of each plan by its number; 0 stands for the sessions that name none.
    """
    totals: dict[int, Use] = {}
    for place in places.values():
        moved = os.environ.get(place["variable"])
        where = Path(moved) / place["below"] if moved else Path.home() / place["path"]
        for use in (from_lines if place["kind"] == "lines" else from_database)(where, project):
            plan = use.plans.most_common(1)[0][0] if use.plans else 0
            totals.setdefault(plan, Use()).add(use)
    return totals


def write_line(path: Path, use: Use) -> bool:
    """Write a plan's `Cost:` line, below its `Status:`.

    Args:
        path: The plan.
        use: What it used.

    Returns:
        False when the plan has a line that counts more sessions, or no `Status:` line; it is then unchanged.
    """
    text = path.read_text(encoding="utf-8")
    known = LINE.search(text)
    if known and int(known.group(1)) > use.sessions:
        return False
    changed, times = re.subn(r"(?m)^(Status:.*\n)", rf"\g<1>Cost: {use}\n", LINE.sub("", text, count=1), count=1)
    if times:
        path.write_text(changed, encoding="utf-8", newline="\n")
    return bool(times)


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Add up what each plan cost.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--write", action="store_true", help="write each plan's figure in the plan")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    settings = project / ".lintel" / "tool-settings" / "sessions.json"
    totals = per_plan(project, json.loads(settings.read_text(encoding="utf-8")) if settings.is_file() else {})
    if not totals:
        print("no session of this project was found on this machine", file=sys.stderr)
        return 2
    for number, use in sorted(totals.items()):
        print(f"{f'plan {number}' if number else 'no plan'}: {use}")
        found = [p for p in (project / "docs" / "plans").glob("*.md") if number and re.match(rf"0*{number}-", p.name)]
        if args.write and found and not write_line(found[0], use):
            print(f"  left as it is: {found[0].name} counts more sessions, or has no Status line")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
