"""Collect what the testers of a release, or of one plan, answered and summarise it.

Usage:
    python .lintel/tools/uat_results.py <folder> [--require-complete]

Reads every *.json in <folder>/results/, extracts the screenshots to
<folder>/results/screenshots/, and writes
<folder>/uat-summary.md.

With --require-complete the exit code is 1 unless every scenario has at
least one pass and no open failure, which lets a pipeline use it as a gate.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import re
import sys
import unicodedata
from pathlib import Path

IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/webp": "webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024
STATUSES = ("pass", "fail", "blocked", "not-run")


class ResultsError(Exception):
    """A problem in the release folder or a results file."""


def slug(text: str) -> str:
    """Lower-case ASCII with hyphens; accents are dropped, not the letters.

    Args:
        text: A tester's name.

    Returns:
        The slug, or `tester` when nothing usable is left.
    """
    plain = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-") or "tester"


def decode_image(data: str) -> tuple[str, bytes] | None:
    """Return (extension, bytes) for a data URL of an accepted image type.

    Args:
        data: The data URL, as a results file stores a screenshot.

    Returns:
        None when the type is not accepted or the content cannot be decoded.
    """
    match = re.match(r"data:([a-z/+.-]+);base64,(.*)$", data, flags=re.S)
    if not match or match.group(1) not in IMAGE_TYPES:
        return None
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except (binascii.Error, ValueError):
        return None
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        return None
    return IMAGE_TYPES[match.group(1)], raw


def overall(statuses: list[str]) -> str:
    """Combine the latest answer of each tester for one scenario.

    Args:
        statuses: One status per tester: `pass`, `fail`, `blocked` or `not-run`.

    Returns:
        `fail` if any tester failed it, else `blocked` if any was blocked, else `pass` if any
        passed, else `not-run`.
    """
    if "fail" in statuses:
        return "fail"
    if "blocked" in statuses:
        return "blocked"
    if "pass" in statuses:
        return "pass"
    return "not-run"


def collect(folder: Path, extract: bool = True) -> dict:
    """Read the scenarios and every results file; extract screenshots.

    Args:
        folder: The folder of the release or of the plan, holding `scenarios.json` and `results/`.
        extract: Whether to write the screenshots to files; without, nothing is written.

    Returns:
        `book`, `scenarios` by id, the `latest` answer of each tester per scenario, `warnings`
        about files or answers set aside, and the results `files` read.

    Raises:
        ResultsError: The scenarios file is missing.
    """
    scenarios_path = folder / "scenarios.json"
    if not scenarios_path.is_file():
        raise ResultsError(f"{scenarios_path} not found")
    book = json.loads(scenarios_path.read_text(encoding="utf-8"))
    scenarios = {s["id"]: s for s in book["scenarios"]}
    results_dir = folder / "results"
    files = sorted(results_dir.glob("*.json")) if results_dir.is_dir() else []
    shots_dir = results_dir / "screenshots"

    # latest[(tester, scenario)] = answer from the highest round, then latest export
    latest: dict[tuple[str, str], dict] = {}
    warnings: list[str] = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            warnings.append(f"{path.name}: not valid JSON, ignored")
            continue
        tester = str(data.get("tester", "")).strip()
        if not tester or not isinstance(data.get("results"), list):
            warnings.append(f"{path.name}: no tester name or no results, ignored")
            continue
        if str(data.get("release")) != str(book["release"]):
            warnings.append(f"{path.name}: is for release {data.get('release')}, ignored")
            continue
        order = (int(data.get("round", 1)), str(data.get("exported", "")))
        for entry in data["results"]:
            sid = entry.get("id")
            status = entry.get("status")
            if sid not in scenarios:
                warnings.append(f"{path.name}: unknown scenario {sid}, ignored")
                continue
            if status not in STATUSES:
                warnings.append(f"{path.name}: scenario {sid} has an unknown status, ignored")
                continue
            if status == "not-run":
                continue
            current = latest.get((tester, sid))
            if current and current["order"] >= order:
                continue
            images: list[str] = []
            for n, shot in enumerate((entry.get("screenshots") or []) if extract else [], 1):
                decoded = decode_image(str(shot.get("data", "")))
                if decoded is None:
                    warnings.append(f"{path.name}: scenario {sid}: screenshot {n} is not a usable image, ignored")
                    continue
                extension, raw = decoded
                shots_dir.mkdir(parents=True, exist_ok=True)
                name = f"{slug(sid)}-{slug(tester)}-r{order[0]}-{n}.{extension}"
                (shots_dir / name).write_bytes(raw)
                images.append(f"results/screenshots/{name}")
            latest[(tester, sid)] = {
                "order": order, "status": status, "round": order[0],
                "comment": str(entry.get("comment", "")).strip(), "images": images,
            }
    return {"book": book, "scenarios": scenarios, "latest": latest, "warnings": warnings, "files": files}


def by_scenario(got: dict) -> dict[str, str]:
    """Give each scenario one result.

    Args:
        got: What `collect` returns.

    Returns:
        The combined status of the testers' latest answers, by scenario id.
    """
    return {sid: overall([a["status"] for (_, s), a in got["latest"].items() if s == sid]) for sid in got["scenarios"]}


def summarise(folder: Path) -> tuple[str, bool]:
    """Return the summary text and whether acceptance is complete.

    Args:
        folder: The folder of the release or of the plan.

    Returns:
        The Markdown summary, and True when every scenario passed.

    Raises:
        ResultsError: The scenarios file is missing.
    """
    got = collect(folder)
    book, scenarios, latest = got["book"], got["scenarios"], got["latest"]
    testers = sorted({tester for tester, _ in latest})
    per_scenario = by_scenario(got)
    counts = {status: sum(1 for v in per_scenario.values() if v == status) for status in STATUSES}
    complete = counts["pass"] == len(scenarios)

    lines = [
        f"# Acceptance results: {book['title']}",
        "",
        f"For {book['release']}. Generated from {len(got['files'])} results file(s) "
        f"by {len(testers)} tester(s). Do not edit; run the script again instead.",
        "",
        f"**{counts['pass']} pass, {counts['fail']} fail, {counts['blocked']} blocked, "
        f"{counts['not-run']} not run, of {len(scenarios)} scenarios.**",
        "",
        "A scenario fails if any tester's latest answer is a failure, and passes only when at "
        "least one tester passed it and none failed or was blocked.",
        "",
        "| Scenario | Criteria | Result | " + " | ".join(testers) + " |" if testers else "| Scenario | Criteria | Result |",
        "|---|---|---|" + "---|" * len(testers),
    ]
    for sid, scenario in scenarios.items():
        cells = [latest[(t, sid)]["status"] if (t, sid) in latest else "" for t in testers]
        row = f"| {sid} {scenario['title']} | {', '.join(scenario.get('criteria', []))} | **{per_scenario[sid]}** |"
        lines.append(row + (" " + " | ".join(cells) + " |" if testers else ""))
    lines.append("")

    open_items = [(sid, t, a) for (t, sid), a in sorted(latest.items(), key=lambda kv: (kv[0][1], kv[0][0]))
                  if a["status"] in ("fail", "blocked")]
    lines.append("## Failures and blocked scenarios")
    lines.append("")
    if not open_items:
        lines.append("None.")
        lines.append("")
    for sid, tester, answer in open_items:
        lines.append(f"### {sid} {scenarios[sid]['title']}: {answer['status']} ({tester}, round {answer['round']})")
        lines.append("")
        lines.append(f"- Expected: {scenarios[sid]['expected']}")
        lines.append(f"- Tester's comment: {answer['comment'] or '(none)'}")
        for image in answer["images"]:
            lines.append(f"- Screenshot: ![{sid}]({image})")
        lines.append("- Triage: <defect | scenario unclear | new request | environment or data>")
        lines.append("")
    not_run = [sid for sid, status in per_scenario.items() if status == "not-run"]
    if not_run:
        lines += ["## Not run by anyone", ""] + [f"- {sid} {scenarios[sid]['title']}" for sid in not_run] + [""]
    if got["warnings"]:
        lines += ["## Files and entries ignored", ""] + [f"- {w}" for w in got["warnings"]] + [""]
    return "\n".join(lines), complete


def main(argv: list[str] | None = None) -> int:
    """Run the results summary from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 written, 1 `--require-complete` given and acceptance is not complete, 2 the folder is invalid.
    """
    parser = argparse.ArgumentParser(description="Summarise what the testers answered.")
    parser.add_argument("folder", type=Path, help="folder containing scenarios.json and results/")
    parser.add_argument("--require-complete", action="store_true", help="exit 1 unless every scenario passes")
    args = parser.parse_args(argv)
    try:
        text, complete = summarise(args.folder)
    except (ResultsError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out = args.folder / "uat-summary.md"
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out}")
    print("acceptance complete" if complete else "acceptance not complete")
    return 1 if args.require_complete and not complete else 0


if __name__ == "__main__":
    raise SystemExit(main())
