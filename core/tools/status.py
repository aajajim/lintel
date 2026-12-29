"""Show where the project stands, from the files the lifecycle already writes.

Usage, from anywhere:
    python .lintel/tools/status.py [project]            write status.html, open it in a browser
    python .lintel/tools/status.py [project] --text     print a short summary
    python .lintel/tools/status.py [project] --json     print everything as JSON
    python .lintel/tools/status.py [project] --watch    rewrite status.html every minute

The project defaults to the folder that contains `.lintel/`. Nothing is
recorded here: every figure is read from `docs/` (brief, domain, spec,
decisions, plans, reviews, test books, screens, lessons, changes, releases, outcomes, alerts, the release log), from `AGENTS.md`, `README.md` and the
git history, each time the script runs. It writes one file, `status.html`, which
is self-contained and should be ignored by git, and never changes any other.

It needs Python 3.10 or later and nothing else. git is used if present.

What it cannot see: work that is not in this working tree (a branch checked
out elsewhere, another machine), and the result of CI.

Exit codes: 0 written or printed; 2 the folder has no `docs/`.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

import uat_results  # noqa: E402

AC = r"AC-(?:[A-Z][A-Z0-9]{1,7}-)?\d+"
STAGES = ("Frame", "Domain", "Spec", "Design", "Skeleton", "Build", "Ship", "Evolve")


class StatusError(Exception):
    """The status cannot be read; reported in one line without a traceback."""


def read(path: Path) -> str:
    """Read a text file without failing.

    Args:
        path: The file to read.

    Returns:
        Its content, or '' when it does not exist or cannot be read.
    """
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def status_of(text: str) -> str:
    """The value of the document's `Status:` line; '' if absent or still the template's choice list.

    Args:
        text: A document's content.

    Returns:
        The status as written, for example `approved`.
    """
    match = re.search(r"(?m)^Status:[ \t]*(.+?)[ \t]*$", text)
    if not match or "|" in match.group(1) or "<" in match.group(1):
        return ""
    return match.group(1)


def title_of(text: str, fallback: str) -> str:
    """Give a document's title without its kind prefix.

    Args:
        text: The document's content.
        fallback: What to return when there is no title or it is still the template's placeholder.

    Returns:
        The first heading, with a leading `Plan 0003:` or similar removed.
    """
    match = re.search(r"(?m)^#[ \t]+(.+?)[ \t]*$", text)
    if not match or re.search(r"<(name|short title|version)>|\bNNNN?\b", match.group(1)):
        return fallback  # still the template's placeholder
    return re.sub(r"^(Brief|Spec|Spec area|Plan|Change|Release|Outcome)\s*[\w.]*:\s*", "", match.group(1)) or match.group(1)


def section(text: str, heading: str) -> str:
    """The body of a level-two section, or ''.

    Args:
        text: Markdown source.
        heading: The section's title, without the `## `.

    Returns:
        The text up to the next level-two heading.
    """
    match = re.search(rf"(?ms)^##[ \t]+{re.escape(heading)}[ \t]*\n(.*?)(?=^##[ \t]|\Z)", text)
    return match.group(1) if match else ""


def table_rows(text: str) -> list[list[str]]:
    """Data rows of the Markdown tables in `text`: header and separator rows left out.

    Args:
        text: Markdown source.

    Returns:
        One list of cell texts per data row.
    """
    rows, header_next = [], True
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            header_next = True
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header_next:
            header_next = False
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if any(cells):
            rows.append(cells)
    return rows


def cited(text: str) -> set[str]:
    """Criterion identifiers named in `text`, ranges such as `AC-1 to AC-4` included.

    Args:
        text: Any text, such as a task line.

    Returns:
        The identifiers, each range expanded.
    """
    found = set(re.findall(AC, text))
    for prefix, first, last in re.findall(
        rf"(AC-(?:[A-Z][A-Z0-9]{{1,7}}-)?)(\d+)\s*(?:to|\u2013|\u2014|\.\.+|\s-\s)\s*(?:AC-(?:[A-Z][A-Z0-9]{{1,7}}-)?)?(\d+)", text
    ):
        if 0 < int(last) - int(first) < 500:
            found.update(f"{prefix}{n}" for n in range(int(first), int(last) + 1))
    return found


def git(project: Path, *args: str) -> str | None:
    """Run a git command in the project.

    Args:
        project: The project's root folder.
        *args: The git arguments.

    Returns:
        What git printed, or None when git is missing or the command failed.
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(project), *args], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def ago(when: str, now: datetime) -> str:
    """Say how long ago a moment was.

    Args:
        when: The moment, in ISO 8601 form.
        now: The present moment.

    Returns:
        A short phrase such as `12 min ago` or `3 days ago`; '' when `when` cannot be read.
    """
    try:
        then = datetime.fromisoformat(when)
    except ValueError:
        return ""
    if then.tzinfo is None:
        then = then.replace(tzinfo=now.tzinfo)
    minutes = int((now - then).total_seconds() // 60)
    if minutes < 1:
        return "just now"
    if minutes < 60:
        return f"{minutes} min ago"
    if minutes < 48 * 60:
        return f"{minutes // 60} h ago"
    return f"{minutes // (24 * 60)} days ago"


def read_git(project: Path, now: datetime) -> dict | None:
    """Read recent history from git.

    Args:
        project: The project's root folder.
        now: The present moment, to word each commit's age.

    Returns:
        `branch` (the current one) and `commits`, the latest 400 on all branches, newest first, each
        with `hash`, `when`, `ago`, `ref`, `subject` and `body`. None when git cannot be read.
    """
    log = git(project, "log", "--all", "-n", "400", "--format=%h%x1f%cI%x1f%S%x1f%s%x1f%b%x1e")
    if log is None:
        return None
    commits = []
    for entry in log.split("\x1e"):
        parts = entry.strip("\n").split("\x1f")
        if len(parts) == 5:
            ref = re.sub(r"^refs/(heads|remotes|tags)/", "", parts[2])
            commits.append({"hash": parts[0], "when": parts[1], "ago": ago(parts[1], now),
                            "ref": ref, "subject": parts[3], "body": parts[4]})
    branch = (git(project, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    return {"branch": branch, "commits": commits}


def read_documents(project: Path, now: datetime) -> list[dict]:
    """When the README and the architecture page last changed, and how many commits came since.

    Args:
        project: The project's root folder.
        now: The present moment.

    Returns:
        One entry per document that exists and git knows.
    """
    documents = []
    for rel in ("README.md", "docs/architecture.md"):
        entry = {"file": rel, "exists": (project / rel).is_file(), "ago": "", "commits_since": None}
        last = git(project, "log", "-1", "--format=%H%x1f%cI", "--", rel)
        if entry["exists"] and last and last.strip():
            commit, when = last.strip().split("\x1f")
            since = git(project, "rev-list", "--count", f"{commit}..HEAD")
            entry["ago"] = ago(when, now)
            entry["commits_since"] = int(since) if since and since.strip().isdigit() else None
        documents.append(entry)
    return documents


def read_criteria(docs: Path) -> tuple[list[dict], str, list[dict]]:
    """Every criterion of the spec, the spec's status, and its slices.

    Args:
        docs: The project's `docs` folder.

    Returns:
        The criteria (identifier, text, the slice each belongs to), the status of the spec index,
        and the slices in the order of the index.
    """
    folder, single = docs / "spec", docs / "spec.md"
    if folder.is_dir():
        files = sorted(p for p in folder.glob("*.md"))
        index = read(folder / "README.md")
    else:
        files, index = ([single] if single.is_file() else []), read(single)
    criteria: list[dict] = []
    for path in files:
        lines = read(path).splitlines()
        for n, line in enumerate(lines):
            match = re.match(rf"\s*[-*]\s*\**({AC})\**\s*[:.]\s*(.*)", line)
            if not match or "<condition>" in line:
                continue
            proof = ""
            for later in lines[n + 1:n + 8]:
                if re.match(r"\s*[-*]\s*\**AC-", later) or later.startswith("#"):
                    break
                found = re.match(r"\s*Proved by:\s*(.*)", later)
                if found:
                    proof = found.group(1).strip()
                    break
            ident = match.group(1)
            area = ident.split("-")[1] if ident.count("-") == 2 else ""
            criteria.append({
                "id": ident, "area": area, "text": match.group(2).strip(),
                "proved": bool(proof) and proof.lower().strip("`. ") != "none" and "<" not in proof,
            })
    slices = []
    for cells in table_rows(section(index, "Slices")):
        if len(cells) >= 3 and re.fullmatch(r"\d+", cells[0]) and cells[1]:
            slices.append({"n": int(cells[0]), "what": cells[1], "ids": sorted(cited(cells[2]))})
    return criteria, status_of(index), slices


def read_book(project: Path, plan: str) -> dict | None:
    """Read what the person has tried of a plan, from the folder its `Test book:` line names.

    Args:
        project: The project's root folder.
        plan: The plan's content.

    Returns:
        None when the plan names no folder. Otherwise `folder`; the `page` to open; `state`:
        `to prepare`, `to try`, `to sort` (answers came back with a failure) or `accepted`; the
        counts `pass`, `fail`, `blocked`, `not-run` and `total`; `ids`, the criteria tried or left
        out with a reason; and `error`, why its files cannot be read, or ''.
    """
    line = re.search(r"(?m)^Test book:[ \t]*`?(docs/trials/[\w.-]+)/?`?(.*)$", plan)
    if not line or "|" in line.group(2):
        return None
    folder = project / line.group(1)
    book = {"folder": line.group(1), "page": "", "state": "to prepare", "total": 0, "ids": set(), "error": "",
            **dict.fromkeys(uat_results.STATUSES, 0)}
    if (folder / "scenarios.json").is_file():
        try:
            got = uat_results.collect(folder, extract=False)
            results = list(uat_results.by_scenario(got).values())
            book["ids"] = cited(" ".join([*got["book"].get("not_tried", {}), *(c for s in got["scenarios"].values() for c in s.get("criteria", []))]))
        except (AttributeError, KeyError, TypeError, ValueError, OSError, uat_results.ResultsError) as exc:
            return {**book, "error": f"cannot be read ({type(exc).__name__}: {exc})"}
        book.update({status: results.count(status) for status in uat_results.STATUSES}, total=len(results))
        rounds = {int(n.group(1)) if (n := re.search(r"-round-(\d+)$", p.stem)) else 1: p for p in folder.glob("uat-test-book*.html")}
        answered = max((a["round"] for a in got["latest"].values()), default=0)
        if rounds:
            book["page"] = f"{line.group(1)}/{rounds[max(rounds)].name}"
            if results and book["pass"] == len(results):
                book["state"] = "accepted"
            else:
                book["state"] = "to sort" if max(rounds) <= answered and book["fail"] + book["blocked"] else "to try"
    if re.match(r"\W*accepted\b", line.group(2)):
        book["state"] = "accepted"
    return book


def read_screens(docs: Path) -> dict | None:
    """Read how far the screens drawn before the code have got.

    Args:
        docs: The project's `docs` folder.

    Returns:
        `status` and the number of screens, `total`; None when none were drawn.
    """
    text = read(docs / "screens" / "README.md")
    return {"status": status_of(text) or "draft", "total": len(table_rows(section(text, "Screens")))} if text else None


def read_plans(docs: Path, commits: list[dict], now: datetime) -> list[dict]:
    """Read every plan and what its Progress section records.

    Args:
        docs: The project's `docs` folder.
        commits: Commits as `read_git` returns them, to find each plan's latest.
        now: The present moment, to count the days a plan has been open.

    Returns:
        One entry per plan in number order, the template left out: `id`, `name`, `file`, `status`,
        tasks `done` and `total`, the task `current` and the `next` one, whether it is `blocked`,
        the last `note`, counts `retried` and `stopped`, `days`, `started` (the day of its first task),
        `cost` as `cost.py` wrote it, `last_commit`, its test `book` as
        `read_book` gives it, and the criteria its tasks cite (`planned_ids`) and its finished tasks cite (`built_ids`).
    """
    plans = []
    for path in sorted((docs / "plans").glob("*.md")):
        number = re.match(r"\d+", path.stem)
        if not number or int(number.group()) == 0:
            continue
        text = read(path)
        tasks = [
            {"n": int(n), "done": mark.lower() == "x", "text": re.sub(r"^\[parallel\]\s*", "", rest).strip(),
             "ids": sorted(cited(rest))}
            for mark, n, rest in re.findall(r"(?m)^\s*[-*] \[([ xX])\]\s*(\d+)[.)]?\s*(.*)$", section(text, "Tasks"))
        ]
        progress = section(text, "Progress")
        last_event: dict[int, tuple[str, str]] = {}
        for day, clock, n, event in re.findall(
            r"(?mi)^\W*(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?\W+task (\d+) (started|verified|failed|blocked)\b", progress
        ):
            last_event[int(n)] = (event.lower(), f"{day}T{clock or '00:00'}:00")
        current = blocked = None
        for task in tasks:
            event = last_event.get(task["n"])
            if task["done"] or not event:
                continue
            entry = {"n": task["n"], "text": task["text"], "since": ago(event[1], now)}
            if event[0] == "started":
                current = entry
            elif event[0] in ("blocked", "failed"):
                blocked = {**entry, "event": event[0]}
        events = re.findall(r"(?mi)^\W*(\d{4}-\d{2}-\d{2})(?:[ T]\d{2}:\d{2})?\W+task \d+ (started|retried|failed|blocked)\b", progress)
        started = sorted(day for day, event in events if event.lower() == "started")
        finished = re.search(r"done on (\d{4}-\d{2}-\d{2})", status_of(text))
        days = None
        if started and finished:
            try:
                days = (datetime.fromisoformat(finished.group(1)) - datetime.fromisoformat(started[0])).days
            except ValueError:
                days = None
        notes = [re.sub(r"^[-*]\s*", "", line.strip()) for line in progress.splitlines()
                 if line.strip() and not line.startswith("Dated notes:")]
        status = status_of(text)
        mine = [c for c in commits if re.search(rf"\bplan 0*{int(number.group())}\b", c["subject"], re.I)]
        todo = [t for t in tasks if not t["done"]]
        plans.append({
            "id": number.group(), "name": title_of(text, path.stem), "file": f"docs/plans/{path.name}",
            "status": status or "draft", "done": len(tasks) - len(todo), "total": len(tasks),
            "current": current, "blocked": blocked,
            "next": {"n": todo[0]["n"], "text": todo[0]["text"]} if todo else None,
            "note": notes[-1][:240] if notes else "",
            "retried": sum(1 for _, e in events if e.lower() == "retried"),
            "stopped": sum(1 for _, e in events if e.lower() in ("failed", "blocked")),
            "days": days,
            "started": started[0] if started else "",
            "cost": cost.group(1) if (cost := re.search(r"(?m)^Cost:[ \t]*(\d.*?)[ \t]*$", text)) else "",
            "last_commit": {k: mine[0][k] for k in ("hash", "ago", "subject")} if mine else None,
            "built_ids": sorted({i for t in tasks if t["done"] for i in t["ids"]}),
            "planned_ids": sorted({i for t in tasks for i in t["ids"]}),
            "book": {k: v for k, v in book.items() if k != "ids"} if (book := read_book(docs.parent, text)) else None,
        })
    return plans


def read_reviews(docs: Path) -> dict[str, dict]:
    """Per plan number: how many review records it has, and the verdict of the latest.

    Args:
        docs: The project's `docs` folder.

    Returns:
        Plan number to `rounds` and `verdict`; the highest round is the latest.
    """
    reviews: dict[str, dict] = {}
    for path in sorted((docs / "reviews").glob("*.md")):
        number = re.match(r"\d+", path.stem)
        if not number or int(number.group()) == 0:
            continue
        verdict = re.search(r"(?mi)^Verdict:[ \t]*(.+?)[ \t]*$", read(path))
        round_ = re.search(r"-round-(\d+)$", path.stem)
        order = int(round_.group(1)) if round_ else 1
        entry = reviews.setdefault(str(int(number.group())), {"rounds": 0, "verdict": "", "latest": 0})
        entry["rounds"] += 1
        if order >= entry["latest"]:
            entry["latest"] = order
            entry["verdict"] = verdict.group(1) if verdict and "|" not in verdict.group(1) else ""
    return reviews


def read_lessons(docs: Path) -> dict:
    """How many lessons are recorded, and how many have an action that is not done.

    Args:
        docs: The project's `docs` folder.

    Returns:
        `total`, `open`, and `open_items`, the start of each lesson still to act on.
    """
    rows = table_rows(read(docs / "lessons.md"))
    open_actions = [r for r in rows if len(r) >= 6 and r[4].lower() not in ("", "-", "none yet")
                    and not r[5].lower().startswith("yes")]
    return {"total": len(rows), "open": len(open_actions), "open_items": [r[2][:120] for r in open_actions[:5]]}


def read_numbered(folder: Path, kind: str) -> list[dict]:
    """Read a folder of numbered documents, such as changes or decisions.

    Args:
        folder: The folder holding files named `NNNN-name.md`.
        kind: The folder's name under `docs`, used to build each file's path.

    Returns:
        One entry per document in number order, the template left out: `id`, `name`, `status`,
        `kind`, the number of open `questions`, and `file`.
    """
    items = []
    for path in sorted(folder.glob("*.md")):
        number = re.match(r"\d+", path.stem)
        if not number or int(number.group()) == 0:
            continue
        text = read(path)
        match = re.search(r"(?m)^Kind:[ \t]*(.+?)[ \t]*$", text)
        items.append({"id": number.group(), "name": title_of(text, path.stem), "status": status_of(text) or "draft",
                      "kind": match.group(1) if match and "|" not in match.group(1) else "",
                      "questions": open_questions(text), "file": f"docs/{kind}/{path.name}"})
    return items


def read_releases(docs: Path) -> list[dict]:
    """Read the release records of a project that delivers by staged release.

    Args:
        docs: The project's `docs` folder.

    Returns:
        One entry per release folder: `version`, `status`, `scenarios` (acceptance-test counts, or
        None before a summary exists) and `signed_off`.
    """
    releases = []
    for record in sorted((docs / "releases").glob("*/release.md")):
        text = read(record)
        summary = read(record.parent / "uat-summary.md")
        match = re.search(r"(\d+) pass, (\d+) fail, (\d+) blocked, (\d+) not run, of (\d+) scenarios", summary)
        signed = re.search(r"\*\*Accepted by:\*\*[ \t]*(\S.*)", text)
        releases.append({
            "version": record.parent.name, "status": status_of(text) or "candidate",
            "scenarios": dict(zip(("pass", "fail", "blocked", "not_run", "total"), map(int, match.groups()))) if match else None,
            "signed_off": bool(signed) and "<" not in signed.group(1),
        })
    return releases


def read_outcomes(project: Path, docs: Path, now: datetime) -> list[dict]:
    """Read the outcome records: production results against the brief's success measure.

    Args:
        project: The project's root folder, from which a follow-up's path is resolved.
        docs: Its `docs` folder.
        now: The present moment, to tell whether a reading is due.

    Returns:
        One entry per record in number order: `id`, `name`, `status`, `file`; the counts `met`,
        `missed` and `other` (too early or not readable) of its readings; `unanswered`, the measures
        not met that have no follow-up, or one naming a document that does not exist; and `state`:
        `measured`, `to confirm` (read, not yet confirmed), `due` or `later`.
    """
    outcomes = []
    for path in sorted((docs / "outcomes").glob("*.md")):
        number = re.match(r"\d+", path.stem)
        if not number or int(number.group()) == 0:
            continue
        text = read(path)
        status = status_of(text)
        rows = [r for r in table_rows(section(text, "Readings")) if len(r) >= 5 and r[4]]
        verdicts = [r[4].lower().strip("`* ") for r in rows]
        unanswered = []
        for row, verdict in zip(rows, verdicts):
            follow_up = row[5].strip("- ") if len(row) > 5 else ""
            named = re.search(r"docs/(?:changes|outcomes)/[\w.-]+\.md", follow_up)
            if verdict != "met" and (not follow_up or named and not (project / named.group()).is_file()):
                unanswered.append(row[0])
        due = re.match(r"due on (\d{4}-\d{2}-\d{2})", status, re.I)
        if status.lower().startswith("measured"):
            state = "measured"
        elif rows:
            state = "to confirm"
        else:
            state = "later" if due and due.group(1) > now.date().isoformat() else "due"
        outcomes.append({
            "id": number.group(), "name": title_of(text, path.stem), "status": status or "no date",
            "file": f"docs/outcomes/{path.name}", "state": state,
            "met": verdicts.count("met"), "missed": verdicts.count("missed"),
            "other": len(verdicts) - verdicts.count("met") - verdicts.count("missed"),
            "unanswered": unanswered,
        })
    return outcomes


def read_alerts(docs: Path) -> list[dict]:
    """Read the records of alerts that are not closed.

    Args:
        docs: The project's `docs` folder.

    Returns:
        One entry per record in number order: `id`, `name`, `status`, how often it was `seen`, and `file`.
    """
    alerts = []
    for path in sorted((docs / "alerts").glob("*.md")):
        text = read(path)
        title = re.search(r"(?m)^# Alert (\d+): (.+?)[ \t]*$", text)
        status = status_of(text) or "open"
        if title and not status.lower().startswith("closed"):
            alerts.append({"id": title.group(1), "name": title.group(2), "status": status,
                           "seen": len(table_rows(section(text, "Seen"))), "file": f"docs/alerts/{path.name}"})
    return alerts


def moment(text: str) -> datetime | None:
    """Read a time from the release log.

    Args:
        text: A cell, such as `2026-01-31 09:30`; the hour may be missing.

    Returns:
        The moment, in UTC, or None when the cell holds none.
    """
    match = re.match(r"(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?", text.strip("` "))
    try:
        return datetime.fromisoformat(f"{match.group(1)}T{match.group(2) or '00:00'}+00:00") if match else None
    except ValueError:
        return None


def read_delivery(docs: Path, plans: list[dict], now: datetime) -> dict | None:
    """Work out how often and how well the project releases, from its release log.

    Args:
        docs: The project's `docs` folder.
        plans: Plans as `read_plans` returns them, for the day each was started.
        now: The present moment; what is older than 90 days before it is not counted.

    Returns:
        `releases` in the last 90 days, `per_week` since the first of them, how many `failed`,
        `recovery_hours`, the median time from failure to restoration, `lead_days`, the median time from
        a plan's first task to its release, `still_failing`, the failed versions not restored, and
        `unreadable`, the rows without a version, a date and a result. None when there is no log.
    """
    if not (docs / "release-log.md").is_file():
        return None
    started = {int(p["id"]): moment(p["started"]) for p in plans if p["started"]}
    first, failed, unreadable = None, 0, 0
    counted, recovery, lead, still = 0, [], [], []
    for row in table_rows(read(docs / "release-log.md")):
        cells = row + [""] * (6 - len(row))
        released, result = moment(cells[1]), cells[3].lower().strip("`* ")
        if not cells[0] or released is None or result not in ("ok", "failed"):
            unreadable += 1
            continue
        broke, restored = moment(cells[4]) or released, moment(cells[5])
        if result == "failed" and restored is None:
            still.append(cells[0])
        if released < now - timedelta(days=90):
            continue
        counted, first = counted + 1, min(first or released, released)
        lead += [(released - begun).total_seconds() / 86400 for n in re.findall(r"\d+", cells[2]) if (begun := started.get(int(n)))]
        if result == "failed":
            failed += 1
            if restored is not None:
                recovery.append((restored - broke).total_seconds() / 3600)
    weeks = max((now - first).total_seconds() / (7 * 86400), 1) if first else 1
    return {"releases": counted, "per_week": round(counted / weeks, 1), "failed": failed,
            "recovery_hours": round(median(recovery), 1) if recovery else None,
            "lead_days": round(median(lead), 1) if lead else None, "still_failing": still, "unreadable": unreadable}


def delivery_lines(delivery: dict) -> list[tuple[str, str]]:
    """Word the delivery figures.

    Args:
        delivery: What `read_delivery` returns.

    Returns:
        Each figure and what it stands for.
    """
    total, failed = delivery["releases"], delivery["failed"]
    share = f" ({round(100 * failed / total)}%)" if total else ""
    hours, days = delivery["recovery_hours"], delivery["lead_days"]
    return [(f"{total}", f"releases in 90 days, {delivery['per_week']} a week"), (f"{failed}{share}", "of them failed"),
            ("none" if hours is None else f"{hours} h", "to restore the service, median"),
            ("unknown" if days is None else f"{days} days", "from a plan's first task to its release, median")]


def open_questions(text: str) -> int:
    """Count the open questions a document lists.

    Args:
        text: The document's content.

    Returns:
        The number of filled rows in its `Open questions` table.
    """
    return sum(1 for cells in table_rows(section(text, "Open questions")) if cells[0])


def read_stages(project: Path, docs: Path, spec_status: str, criteria: list[dict], plans: list[dict],
                changes: list[dict], releases: list[dict], outcomes: list[dict]) -> list[dict]:
    """Work out how far each stage of the lifecycle has got.

    Args:
        project: The project's root folder.
        docs: Its `docs` folder.
        spec_status: The status of the spec index.
        criteria: Criteria as `read_criteria` returns them.
        plans: Plans as `read_plans` returns them.
        changes: Change documents as `read_numbered` returns them.
        releases: Releases as `read_releases` returns them.
        outcomes: Outcome records as `read_outcomes` returns them.

    Returns:
        The stages in order, each with `n`, `name`, `state` (`empty`, `started` or `done`) and a
        one-line `detail`.
    """
    brief = read(docs / "brief.md")
    brief_status = status_of(brief)
    invariants = table_rows(read(docs / "domain" / "invariants.md"))
    enforced = sum(1 for r in invariants if len(r) > 2 and r[2] and "not yet" not in r[2].lower())
    terms = len(table_rows(read(docs / "domain" / "glossary.md")))
    decisions = [p for p in (docs / "decisions").glob("*.md") if not p.stem.startswith("0000")]
    contracts = [p for p in (docs / "integrations").glob("*.md") if not p.stem.startswith("0000")]
    commands = section(read(project / "AGENTS.md"), "Commands")
    wired = bool(re.search(r"(?m)^- .*`[^`]+`", commands)) and "`TODO`" not in commands
    tasks_done, tasks_total = sum(p["done"] for p in plans), sum(p["total"] for p in plans)
    shipped = [p for p in plans if p["status"].lower().startswith("done")]
    live = [r for r in releases if r["status"].lower().startswith("in production")]

    def approval(status: str, has_content: bool) -> str:
        if status.lower().startswith("approved"):
            return "done"
        return "started" if has_content else "empty"

    rows = [
        ("Frame", approval(brief_status, bool(brief_status)), brief_status or "brief not written"),
        ("Domain", "started" if invariants or terms else "empty",
         f"{terms} terms, {len(invariants)} invariants, {enforced} enforced by a check" if invariants or terms else "not written"),
        ("Spec", approval(spec_status, bool(criteria)),
         f"{spec_status or 'draft'}, {len(criteria)} criteria" if criteria or spec_status else "not written"),
        ("Design", "started" if decisions or contracts else "empty",
         f"{len(decisions)} decisions, {len(contracts)} integration contracts" if decisions or contracts else "none recorded"),
        ("Skeleton", "started" if wired else "empty",
         "check command written in AGENTS.md" if wired else "check command not yet in AGENTS.md"),
        ("Build", "empty" if not tasks_total else "done" if tasks_done == tasks_total else "started",
         f"{tasks_done} of {tasks_total} tasks done, in {len(plans)} plans" if plans else "no plan yet"),
        ("Ship", "empty" if not shipped and not live else "done" if plans and len(shipped) == len(plans) else "started",
         f"{len(shipped)} of {len(plans)} plans marked done"
         + (f", {len(live)} release(s) in production" if releases else "") if plans or releases else "nothing shipped"),
        ("Evolve", "started" if changes or outcomes else "empty",
         f"{len(changes)} change document(s)"
         + (f", {sum(o['state'] == 'measured' for o in outcomes)} of {len(outcomes)} outcome(s) measured" if outcomes else "")
         if changes or outcomes else "no change yet"),
    ]
    stages = [{"n": n, "name": name, "state": state, "detail": detail} for n, (name, state, detail) in enumerate(rows, 1)]
    # Domain, Design and Skeleton have no approval line in their files: they count as done once a later stage has started.
    for stage in stages:
        if stage["name"] in ("Domain", "Design", "Skeleton") and stage["state"] == "started":
            if any(s["state"] != "empty" for s in stages[stage["n"]:6]):
                stage["state"] = "done"
    return stages


def next_step(stages: list[dict], plans: list[dict], criteria: list[dict], slices: list[dict],
              brief_status: str, spec_status: str, screens: dict | None = None, front_end: bool = False) -> dict:
    """Say what to do next, as one step of the lifecycle.

    Args:
        stages: Stages as `read_stages` returns them.
        plans: Plans with their `review_rounds` and `verdict`.
        criteria: Criteria with their `planned` mark.
        slices: Slices as `read_criteria` returns them.
        brief_status: The status of the brief.
        spec_status: The status of the spec index.
        screens: What `read_screens` returns.
        front_end: Whether the project has a front-end profile.

    Returns:
        `do`, the step, naming the workflow to run; and `why`, one sentence.
    """
    state = {s["name"]: s["state"] for s in stages}
    for plan in plans:
        label, status = f"plan {plan['id']} ({plan['name']})", plan["status"].lower()
        if status.startswith("done"):
            continue
        if plan["blocked"]:
            return {"do": f"Answer what stopped task {plan['blocked']['n']} of {label}, then /run",
                    "why": "Its Progress notes say what happened."}
        if status.startswith("needs replanning"):
            return {"do": f"/plan, to redo {label}", "why": "A change made it out of date."}
        if not plan["total"] or status.startswith("draft"):
            return {"do": f"Read and approve {label}, then /run", "why": "Nothing is built before you approve its plan."}
        if plan["done"] < plan["total"]:
            return {"do": f"/run, for {label}", "why": f"{plan['done']} of its {plan['total']} tasks are done."}
        if not plan["review_rounds"]:
            return {"do": f"/review, for {label}", "why": "Every task is done and no review is recorded."}
        if plan["verdict"].lower().startswith("not ready"):
            return {"do": f"/run, for {label}", "why": "The review left findings that block the merge."}
        book = plan["book"]
        if book and book["error"]:
            return {"do": f"/try, for {label}", "why": f"{book['folder']}/scenarios.json {book['error']}."}
        if book and book["state"] == "to prepare":
            return {"do": f"/try, for {label}", "why": "It is built and reviewed; this prepares the page on which you try it."}
        if book and book["state"] == "to try":
            return {"do": f"Open {book['page']} and try {label}", "why": f"{book['not-run'] or book['total']} scenario(s) to try. "
                    f"Put the file it exports in {book['folder']}/results/, then /try"}
        if book and book["state"] == "to sort":
            return {"do": f"/try, for {label}", "why": f"{book['fail'] + book['blocked']} scenario(s) did not pass."}
        if book:
            return {"do": f"Approve the merge of {label}, then /ship", "why": "It is built, reviewed and tried."}
        return {"do": f"Try what {label} built, approve the merge, then /ship", "why": "It is built and reviewed."}
    if not criteria:
        if state["Frame"] == "empty":
            return {"do": "/frame, or /adopt if the code already exists",
                    "why": "The brief comes first: the problem, the users and how success is measured."}
        if state["Frame"] != "done":
            return {"do": "Read docs/brief.md and approve it", "why": f"Its status is: {brief_status}."}
        if state["Domain"] == "empty":
            return {"do": "/domain", "why": "The brief is approved; its words and rules come before the spec."}
        return {"do": "/spec", "why": "The spec has no acceptance criterion yet."}
    if not spec_status.lower().startswith("approved"):
        return {"do": "Read the spec and approve it", "why": "Nothing is built from a draft."}
    if not plans:
        if screens and not screens["status"].lower().startswith("approved"):
            return {"do": "Open screens.html (python .lintel/tools/screens.py writes it) and approve the screens",
                    "why": "Builders match them, so a change is cheap now."}
        if state["Skeleton"] == "empty" and front_end and not screens:
            return {"do": "/screens, or /skeleton to go without", "why": "You see and approve the screens before any code."}
        if state["Skeleton"] == "empty":
            return {"do": "/integrate for each external system, then /skeleton",
                    "why": "The empty application comes first, with its checks and its deployment."}
        return {"do": "/plan, for slice 1; run /skeleton before it if that was not done",
                "why": "The spec is approved and nothing is planned."}
    waiting = {c["id"] for c in criteria if not c["planned"]}
    for part in slices:
        if waiting & set(part["ids"]):
            return {"do": f"/plan, for slice {part['n']}: {part['what']}", "why": "It has criteria that are in no plan."}
    if waiting:
        return {"do": "/plan", "why": f"{len(waiting)} criteria are in no plan."}
    return {"do": "/measure when results are due, /spec to add something, /tidy every few plans",
            "why": "Every criterion is planned and every plan is done."}


def collect(project: Path, now: datetime | None = None) -> dict:
    """Everything the status view shows, as plain data.

    Args:
        project: The project's root folder.
        now: The present moment; the system clock when left out.

    Returns:
        A dictionary that can be written as JSON; `as_text` and `as_html` both read it.

    Raises:
        StatusError: The project has no `docs` folder.
    """
    now = now or datetime.now(timezone.utc).astimezone()
    docs = project / "docs"
    if not docs.is_dir():
        raise StatusError(f"{project} has no docs/ folder; there is nothing to report")
    try:
        manifest = json.loads(read(project / ".lintel" / "manifest.json") or "{}")
    except json.JSONDecodeError:
        manifest = {}
    history = read_git(project, now)
    commits = history["commits"] if history else []
    criteria, spec_status, slices = read_criteria(docs)
    plans = read_plans(docs, commits, now)
    changes = read_numbered(docs / "changes", "changes")
    releases = read_releases(docs)
    outcomes = read_outcomes(project, docs, now)
    alerts, delivery = read_alerts(docs), read_delivery(docs, plans, now)
    reviews = read_reviews(docs)
    lessons, screens = read_lessons(docs), read_screens(docs)
    profiles = [p.get("id", "") for p in manifest.get("profiles", []) if isinstance(p, dict)]
    for plan in plans:
        review = reviews.get(str(int(plan["id"])), {"rounds": 0, "verdict": ""})
        plan["review_rounds"], plan["verdict"] = review["rounds"], review["verdict"]

    in_commits = cited("\n".join(c["subject"] + "\n" + c["body"] for c in commits))
    built = {i for p in plans for i in p["built_ids"]} | in_commits
    planned = {i for p in plans for i in p["planned_ids"]} | built
    for criterion in criteria:
        criterion["built"] = criterion["id"] in built
        criterion["planned"] = criterion["id"] in planned

    def count(items: list[dict]) -> dict:
        return {"total": len(items), "planned": sum(c["planned"] for c in items),
                "built": sum(c["built"] for c in items), "proved": sum(c["proved"] for c in items)}

    by_id = {c["id"]: c for c in criteria}
    areas = sorted({c["area"] for c in criteria if c["area"]})
    brief = read(docs / "brief.md")

    waiting: list[str] = []
    brief_status = status_of(brief)
    if brief_status and not brief_status.lower().startswith("approved"):
        waiting.append("Brief is a draft: read it and approve it (docs/brief.md)")
    if criteria and not spec_status.lower().startswith("approved"):
        waiting.append("Spec is not approved yet")
    if screens and not screens["status"].lower().startswith("approved"):
        waiting.append("Screens are a draft: look at screens.html and approve them (docs/screens/)")
    for plan in plans:
        label = f"Plan {plan['id']} ({plan['name']})"
        status = plan["status"].lower()
        if plan["blocked"]:
            waiting.append(f"{label}: task {plan['blocked']['n']} {plan['blocked']['event']}, see its Progress notes")
        if status.startswith("draft"):
            waiting.append(f"{label}: waiting for your approval")
        elif status.startswith("needs replanning"):
            waiting.append(f"{label}: needs replanning after a change")
        elif plan["total"] and plan["done"] == plan["total"] and not status.startswith("done"):
            if not plan["review_rounds"]:
                waiting.append(f"{label}: every task is done; no review record in docs/reviews/ yet")
            elif plan["verdict"].lower().startswith("not ready"):
                waiting.append(f"{label}: reviewed, not ready; blocking findings remain")
            elif plan["book"] and plan["book"]["state"] == "to try":
                waiting.append(f"{label}: reviewed; try it with {plan['book']['page']} before you approve the merge")
            elif plan["book"] and plan["book"]["state"] != "accepted":
                waiting.append(f"{label}: reviewed; its test book is {plan['book']['state']} with the try workflow")
            else:
                waiting.append(f"{label}: reviewed, {plan['verdict'] or 'no verdict'}; read the record, then approve the merge")
    for change in changes:
        if change["status"].lower().startswith("draft"):
            waiting.append(f"Change {change['id']} ({change['name']}): draft, waiting for your decision")
    for release in releases:
        status = release["status"].lower()
        if status.startswith(("candidate", "in acceptance")) and not release["signed_off"]:
            waiting.append(f"Release {release['version']}: {release['status']}, not signed off")
    for outcome in outcomes:
        label = f"Outcome {outcome['id']} ({outcome['name']})"
        if outcome["state"] == "due":
            waiting.append(f"{label}: {outcome['status']}; bring the production figures and run the measure workflow")
        elif outcome["state"] == "to confirm":
            waiting.append(f"{label}: readings waiting for your confirmation")
        elif outcome["unanswered"]:
            waiting.append(f"{label}: no follow-up for {', '.join(outcome['unanswered'])}")
    for alert in alerts:
        label = f"Alert {alert['id']} ({alert['name']}, seen {alert['seen']} time(s))"
        if alert["status"].lower().startswith("open"):
            waiting.append(f"{label}: no proposal yet; run the triage workflow")
        elif alert["status"].lower().startswith("proposed"):
            waiting.append(f"{label}: a proposal is waiting for your decision ({alert['file']})")
    if delivery:
        waiting += [f"Release {version}: failed, not restored in docs/release-log.md" for version in delivery["still_failing"]]
        if delivery["unreadable"]:
            waiting.append(f"{delivery['unreadable']} row(s) of docs/release-log.md cannot be read")
    questions = open_questions(brief) + sum(c["questions"] for c in changes)
    spec_files = sorted((docs / "spec").glob("*.md")) if (docs / "spec").is_dir() else [docs / "spec.md"]
    questions += sum(open_questions(read(p)) for p in spec_files)
    if questions:
        waiting.append(f"{questions} open question(s) in the brief, the spec or the changes")
    if lessons["open"]:
        waiting.append(f"{lessons['open']} lesson(s) with an action not done (docs/lessons.md)")

    stages = read_stages(project, docs, spec_status, criteria, plans, changes, releases, outcomes)
    return {
        "project": title_of(brief, project.name),
        "next": next_step(stages, plans, criteria, slices, brief_status, spec_status,
                          screens, any(p.startswith("frontend/") for p in profiles)),
        "generated": now.isoformat(timespec="minutes"),
        "lintel": manifest.get("framework_version", ""),
        "profiles": profiles,
        "git": {"branch": history["branch"],
                "recent": [{k: c[k] for k in ("hash", "ago", "ref", "subject")} for c in commits[:12]]} if history else None,
        "stages": stages,
        "criteria": {**count(criteria),
                     "areas": [{"prefix": a, **count([c for c in criteria if c["area"] == a])} for a in areas],
                     "slices": [{"n": s["n"], "what": s["what"], **count([by_id[i] for i in s["ids"] if i in by_id])}
                                for s in slices]},
        "plans": [{k: v for k, v in p.items() if k not in ("built_ids", "planned_ids")} for p in plans],
        "screens": screens,
        "changes": [{k: c[k] for k in ("id", "name", "status", "kind")} for c in changes],
        "documents": read_documents(project, now),
        "lessons": lessons,
        "flow": {"retried": sum(p["retried"] for p in plans), "stopped": sum(p["stopped"] for p in plans),
                 "review_rounds": sum(p["review_rounds"] for p in plans),
                 "second_reviews": sum(1 for p in plans if p["review_rounds"] > 1)},
        "releases": releases,
        "outcomes": outcomes,
        "alerts": alerts,
        "delivery": delivery,
        "waiting": waiting,
    }


def as_text(data: dict) -> str:
    """A summary short enough for a terminal or an agent's report.

    Args:
        data: What `collect` returns.

    Returns:
        A few lines of plain text.
    """
    crit = data["criteria"]
    reached = [s for s in data["stages"] if s["state"] != "empty"]
    lines = [f"{data['project']}  ({data['generated']})"]
    lines.append("Stages: " + (", ".join(
        f"{s['name']} {'done' if s['state'] == 'done' else 'in progress'}" for s in reached) or "nothing written yet"))
    if crit["total"]:
        lines.append(f"Criteria: {crit['built']} of {crit['total']} built, {crit['proved']} proved by a test")
    for plan in data["plans"]:
        line = f"Plan {plan['id']} {plan['name']}: {plan['done']}/{plan['total']} tasks, {plan['status']}"
        if plan["current"]:
            line += f"; building task {plan['current']['n']} (started {plan['current']['since']})"
        elif plan["next"] and not plan["status"].lower().startswith(("draft", "done")):
            line += f"; next is task {plan['next']['n']}"
        if plan["cost"]:
            line += f"; cost {plan['cost']}"
        if plan["book"]:
            line += f"; test book {plan['book']['state']}" + (f", {plan['book']['pass']} of {plan['book']['total']} pass" if plan["book"]["total"] else "")
        lines.append(line)
    flow = data["flow"]
    if data["plans"]:
        lines.append(f"Flow: {flow['retried']} task(s) retried, {flow['stopped']} failed or blocked, "
                     f"{flow['second_reviews']} plan(s) reviewed more than once; "
                     f"{data['lessons']['total']} lesson(s), {data['lessons']['open']} with an action open")
    if data["delivery"]:
        lines.append("Delivery: " + "; ".join(f"{figure} {what}" for figure, what in delivery_lines(data["delivery"])))
    for release in data["releases"]:
        line = f"Release {release['version']}: {release['status']}"
        if release["scenarios"]:
            s = release["scenarios"]
            line += f"; {s['pass']} pass, {s['fail']} fail, of {s['total']} scenarios"
        lines.append(line)
    for outcome in data["outcomes"]:
        lines.append(f"Outcome {outcome['id']} {outcome['name']}: {outcome['status']}; "
                     f"{outcome['met']} met, {outcome['missed']} missed, {outcome['other']} undecided")
    if data["git"] and data["git"]["recent"]:
        last = data["git"]["recent"][0]
        lines.append(f"Last commit: {last['ago']}, {last['subject'][:70]}")
    for doc in data["documents"]:
        if not doc["exists"]:
            lines.append(f"{doc['file']}: missing")
        elif doc["commits_since"]:
            lines.append(f"{doc['file']}: last changed {doc['ago']}, {doc['commits_since']} commit(s) since")
    lines.append(f"Next: {data['next']['do']}. {data['next']['why']}")
    lines.append("Waiting for you:" if data["waiting"] else "Waiting for you: nothing")
    lines += [f"  - {item}" for item in data["waiting"]]
    return "\n".join(lines)


CSS = """
:root{--bg:#f6f8fa;--card:#fff;--ink:#1f2328;--muted:#57606a;--line:#d0d7de;--track:#dbe6fa;--fill:#3b6fd4;
--good:#1a7f37;--warn:#9a6700;--warnbg:#fff8c5}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--card:#161b22;--ink:#e6edf3;--muted:#9198a1;--line:#30363d;
--track:#1f2f4d;--fill:#6c9bf0;--good:#53c556;--warn:#e3b341;--warnbg:#2b2411}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif}
main{max-width:1080px;margin:0 auto;padding:20px 16px 48px}
h1{font-size:22px;margin:0}h2{font-size:15px;margin:0 0 12px;letter-spacing:.02em}
.sub{color:var(--muted);font-size:13px;margin:4px 0 18px}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:0 0 14px}
.wait{background:var(--warnbg);border-color:var(--warn)}.wait h2{color:var(--warn)}
ul{margin:0;padding-left:20px}li{margin:3px 0}
.stages{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:8px}
.stage{border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.stage b{display:block;font-size:14px}.stage small{color:var(--muted);font-size:12px;display:block}
.state{font-size:12px;font-weight:600;color:var(--muted)}.state.done{color:var(--good)}.state.started{color:var(--fill)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:14px}
.tile .n{font-size:26px;font-weight:600}.tile .l{color:var(--muted);font-size:13px}
.meter{height:8px;border-radius:4px;background:var(--track);overflow:hidden;margin:6px 0 2px}
.meter i{display:block;height:100%;border-radius:4px;background:var(--fill)}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:6px 8px;border-top:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;font-size:12.5px;border-top:0}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;width:76px}
.plan{border-top:1px solid var(--line);padding:12px 0}.plan:first-of-type{border-top:0;padding-top:0}
.plan .head{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
.muted{color:var(--muted);font-size:13px}.now{font-weight:600}
.scroll{overflow-x:auto}a{color:var(--fill)}code{font-size:12.5px}
footer{color:var(--muted);font-size:12.5px;margin-top:18px}
"""

MARK = {"done": "\u2713 done", "started": "\u25cf in progress", "empty": "\u25cb not started"}


def meter(done: int, total: int, label: str) -> str:
    """Draw a progress bar.

    Args:
        done: How many are finished.
        total: Out of how many.
        label: What is counted, read aloud by a screen reader.

    Returns:
        The bar as an HTML fragment.
    """
    share = round(100 * done / total) if total else 0
    return (f'<div class="meter" role="img" aria-label="{html.escape(label)}: {done} of {total}" '
            f'title="{done} of {total} ({share}%)"><i style="width:{share}%"></i></div>')


def as_html(data: dict, refresh: int = 0) -> str:
    """Render the status page.

    Args:
        data: What `collect` returns.
        refresh: Seconds after which the page reloads itself; 0 for never.

    Returns:
        A complete HTML document that needs no other file and no network.
    """
    e = html.escape
    crit = data["criteria"]
    out = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">']
    if refresh:
        out.append(f'<meta http-equiv="refresh" content="{refresh}">')
    out.append(f"<title>Status: {e(data['project'])}</title><style>{CSS}</style></head><body><main>")
    out.append(f"<h1>{e(data['project'])}</h1>")
    sub = [f"generated {e(data['generated'].replace('T', ' '))}"]
    if data["git"]:
        sub.append(f"branch <code>{e(data['git']['branch'])}</code>")
        if data["git"]["recent"]:
            sub.append(f"last commit {e(data['git']['recent'][0]['ago'])}")
    if refresh:
        sub.append(f"reloads every {refresh} s")
    out.append(f'<p class="sub">{" · ".join(sub)}</p>')

    out.append(f'<section><h2>Next step</h2><div class="now">{e(data["next"]["do"])}</div>'
               f'<div class="muted">{e(data["next"]["why"])}</div></section>')
    out.append('<section class="wait"><h2>Waiting for you</h2>' if data["waiting"] else "<section><h2>Waiting for you</h2>")
    if data["waiting"]:
        out.append("<ul>" + "".join(f"<li>{e(item)}</li>" for item in data["waiting"]) + "</ul>")
    else:
        out.append('<p class="muted">Nothing. No draft to approve, no plan blocked, no open question.</p>')
    out.append("</section>")

    out.append('<section><h2>Lifecycle</h2><div class="stages">')
    for stage in data["stages"]:
        out.append(f'<div class="stage"><b>{stage["n"]} {e(stage["name"])}</b>'
                   f'<span class="state {stage["state"]}">{MARK[stage["state"]]}</span>'
                   f'<small>{e(stage["detail"])}</small></div>')
    out.append("</div></section>")

    out.append("<section><h2>Acceptance criteria</h2>")
    if crit["total"]:
        out.append('<div class="tiles">')
        for key, label in (("planned", "in a plan"), ("built", "built"), ("proved", "proved by a test")):
            out.append(f'<div class="tile"><div class="n">{crit[key]}<span class="muted"> of {crit["total"]}</span></div>'
                       f'<div class="l">{label}</div>{meter(crit[key], crit["total"], label)}</div>')
        out.append("</div>")
        for heading, rows, name in (("Slice", crit["slices"], lambda r: f"{r['n']}. {r['what']}"),
                                    ("Area", crit["areas"], lambda r: r["prefix"])):
            if rows:
                out.append(f'<div class="scroll"><table><tr><th>{heading}</th><th class="num">Criteria</th>'
                           '<th class="num">Built</th><th class="num">Proved</th><th style="width:28%">Built</th></tr>')
                for row in rows:
                    out.append(f'<tr><td>{e(name(row))}</td><td class="num">{row["total"]}</td>'
                               f'<td class="num">{row["built"]}</td><td class="num">{row["proved"]}</td>'
                               f'<td>{meter(row["built"], row["total"], "built")}</td></tr>')
                out.append("</table></div>")
    else:
        out.append('<p class="muted">The spec has no acceptance criterion yet.</p>')
    out.append("</section>")

    out.append("<section><h2>Plans</h2>")
    if not data["plans"]:
        out.append('<p class="muted">No plan yet.</p>')
    for plan in data["plans"]:
        out.append(f'<div class="plan"><div class="head"><b>Plan {e(plan["id"])}: {e(plan["name"])}</b>'
                   f'<span class="muted">{e(plan["status"])} · {plan["done"]} of {plan["total"]} tasks</span></div>'
                   f'{meter(plan["done"], plan["total"], "tasks done")}')
        if plan["current"]:
            out.append(f'<div class="now">\u25cf Building task {plan["current"]["n"]}: {e(plan["current"]["text"][:160])} '
                       f'<span class="muted">(started {e(plan["current"]["since"])})</span></div>')
        elif plan["next"] and not plan["status"].lower().startswith("done"):
            out.append(f'<div class="muted">Next: task {plan["next"]["n"]}, {e(plan["next"]["text"][:160])}</div>')
        if plan["blocked"]:
            out.append(f'<div class="now">! Task {plan["blocked"]["n"]} {e(plan["blocked"]["event"])}</div>')
        if plan["last_commit"]:
            out.append(f'<div class="muted">Last commit {e(plan["last_commit"]["ago"])}: {e(plan["last_commit"]["subject"][:120])}</div>')
        if plan["note"]:
            out.append(f'<div class="muted">Last note: {e(plan["note"])}</div>')
        out.append("</div>")
    out.append("</section>")

    books = [p for p in data["plans"] if p["book"]]
    if books or data["screens"]:
        out.append("<section><h2>Yours to try</h2>")
        if data["screens"]:
            out.append(f'<p><a href="screens.html">Screens</a> <span class="muted">{data["screens"]["total"]} drawn, '
                       f'{e(data["screens"]["status"])}; <code>python .lintel/tools/screens.py</code> writes the page</span></p>')
        if books:
            out.append('<div class="scroll"><table><tr><th>Plan</th><th>Test book</th><th class="num">Works</th>'
                       '<th class="num">Does not</th><th class="num">Not tried</th></tr>')
            for plan in books:
                book = plan["book"]
                name = f'<a href="{e(book["page"])}">{e(book["state"])}</a>' if book["page"] else e(book["state"])
                out.append(f'<tr><td>{e(plan["id"])} {e(plan["name"])}</td><td>{name}</td><td class="num">{book["pass"]}</td>'
                           f'<td class="num">{book["fail"] + book["blocked"]}</td><td class="num">{book["not-run"]}</td></tr>')
            out.append("</table></div>")
        out.append("</section>")

    if data["plans"]:
        out.append('<section><h2>Flow</h2><div class="scroll"><table><tr><th>Plan</th><th class="num">Retried</th>'
                   '<th class="num">Stopped</th><th class="num">Reviews</th><th>Last verdict</th>'
                   '<th class="num">Days</th><th>Cost</th></tr>')
        for plan in data["plans"]:
            days = "" if plan["days"] is None else plan["days"]
            out.append(f'<tr><td>{e(plan["id"])} {e(plan["name"])}</td><td class="num">{plan["retried"]}</td>'
                       f'<td class="num">{plan["stopped"]}</td><td class="num">{plan["review_rounds"]}</td>'
                       f'<td>{e(plan["verdict"])}</td><td class="num">{days}</td><td>{e(plan["cost"])}</td></tr>')
        lessons = data["lessons"]
        out.append('</table></div><p class="muted">Retried: tasks handed to a second builder. Stopped: tasks that '
                   'failed twice or were blocked. Days: from the first task started to the plan marked done. '
                   'Cost: what the sessions of a plan used, as `cost.py --write` last wrote it. '
                   f'Lessons recorded: {lessons["total"]}, with an action not done: {lessons["open"]}.</p></section>')

    if data["delivery"]:
        out.append('<section><h2>Delivery</h2><div class="tiles">')
        out += [f'<div class="tile"><div class="n">{e(figure)}</div><div class="l">{e(what)}</div></div>'
                for figure, what in delivery_lines(data["delivery"])]
        out.append('</div><p class="muted">From docs/release-log.md, the last 90 days. A failed release had to be rolled '
                   'back, or corrected in a hurry because of what it broke.</p></section>')

    if data["releases"]:
        out.append('<section><h2>Releases</h2><div class="scroll"><table><tr><th>Version</th><th>Status</th>'
                   '<th class="num">Pass</th><th class="num">Fail</th><th class="num">Not tested</th><th>Signed off</th></tr>')
        for release in data["releases"]:
            s = release["scenarios"]
            cells = (s["pass"], s["fail"], s["blocked"] + s["not_run"]) if s else ("", "", "")
            out.append(f'<tr><td>{e(release["version"])}</td><td>{e(release["status"])}</td>'
                       + "".join(f'<td class="num">{c}</td>' for c in cells)
                       + f'<td>{"yes" if release["signed_off"] else "no"}</td></tr>')
        out.append("</table></div></section>")

    if data["outcomes"]:
        out.append('<section><h2>Outcomes</h2><div class="scroll"><table><tr><th>#</th><th>Outcome</th><th>Status</th>'
                   '<th class="num">Met</th><th class="num">Missed</th><th class="num">Undecided</th></tr>')
        for outcome in data["outcomes"]:
            out.append(f'<tr><td>{e(outcome["id"])}</td><td>{e(outcome["name"])}</td><td>{e(outcome["status"])}</td>'
                       + "".join(f'<td class="num">{outcome[k]}</td>' for k in ("met", "missed", "other")) + "</tr>")
        out.append('</table></div><p class="muted">Production results against the success measure of the brief. '
                   'Undecided: too early to tell, or not readable.</p></section>')

    if data["changes"]:
        out.append('<section><h2>Changes</h2><div class="scroll"><table><tr><th>#</th><th>Change</th><th>Kind</th><th>Status</th></tr>')
        for change in data["changes"]:
            out.append(f'<tr><td>{e(change["id"])}</td><td>{e(change["name"])}</td><td>{e(change["kind"])}</td>'
                       f'<td>{e(change["status"])}</td></tr>')
        out.append("</table></div></section>")

    out.append('<section><h2>Documents for a newcomer</h2><div class="scroll"><table><tr><th>Document</th>'
               '<th>Last changed</th><th class="num">Commits since</th></tr>')
    for doc in data["documents"]:
        since = "" if doc["commits_since"] is None else doc["commits_since"]
        changed = e(doc["ago"]) or "not committed yet" if doc["exists"] else "missing"
        out.append(f'<tr><td><code>{e(doc["file"])}</code></td><td>{changed}</td><td class="num">{since}</td></tr>')
    out.append('</table></div><p class="muted">Whether they still match the code is checked by '
               '<code>python .lintel/tools/docs_check.py</code>, part of the check command.</p></section>')

    if data["git"] and data["git"]["recent"]:
        out.append('<section><h2>Recent commits</h2><div class="scroll"><table><tr><th>When</th><th>Branch</th><th>Commit</th></tr>')
        for commit in data["git"]["recent"]:
            out.append(f'<tr><td class="muted" style="white-space:nowrap">{e(commit["ago"])}</td>'
                       f'<td><code>{e(commit["ref"])}</code></td><td>{e(commit["subject"][:140])}</td></tr>')
        out.append("</table></div></section>")

    profiles = ", ".join(data["profiles"])
    out.append(f'<footer>Read from the files in <code>docs/</code>, <code>AGENTS.md</code> and the git history of this '
               f'working tree; nothing is recorded here. Not shown: work in another checkout, and CI results. '
               f'Domain, Design and Skeleton have no approval line, so they count as done once a later stage has started.'
               f'{" Lintel " + e(data["lintel"]) + ": " + e(profiles) + "." if data["lintel"] else ""}</footer>')
    out.append("</main></body></html>\n")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    """Run the status view from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 shown or written, 2 the project cannot be read or an option is wrong.
    """
    parser = argparse.ArgumentParser(description="Show where the project stands, from its files.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--text", action="store_true", help="print a short summary instead of writing the page")
    parser.add_argument("--json", action="store_true", help="print everything as JSON instead of writing the page")
    parser.add_argument("--out", type=Path, help="where to write the page (default: status.html in the project)")
    parser.add_argument("--watch", type=int, nargs="?", const=60, default=0, metavar="SECONDS",
                        help="rewrite the page every SECONDS (default 60) until interrupted")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    try:
        data = collect(project)
    except StatusError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    if args.text:
        print(as_text(data))
        return 0
    out = args.out or project / "status.html"
    if args.watch and args.watch < 5:
        args.watch = 5
    out.write_text(as_html(data, args.watch), encoding="utf-8", newline="\n")
    print(f"wrote {out}")
    if args.out is None and git(project, "rev-parse", "--git-dir") is not None and git(project, "check-ignore", "-q", "status.html") is None:
        print("note: status.html is not ignored by git; add it to .gitignore")
    try:
        while args.watch:
            time.sleep(args.watch)
            out.write_text(as_html(collect(project), args.watch), encoding="utf-8", newline="\n")
    except KeyboardInterrupt:
        pass
    except StatusError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
