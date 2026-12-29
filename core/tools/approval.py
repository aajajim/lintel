"""Say whether a change may be merged without waiting for a person.

Usage, from anywhere:
    python .lintel/tools/approval.py [project] [--base REF]
    python .lintel/tools/approval.py [project] --evidence

A person approves every merge. A project may let the pipeline merge the
changes that can hurt least, and a person reads them afterwards. This says yes
only when all of it holds:

- a person has turned it on: `docs/light-approval.md` on the main branch says
  `Status: on`, who decided it and a limit, and the change does not touch it;
- the evidence is there: 50 plans reviewed on the main branch, and since then
  no blocking defect found later in a change rated low;
- no installed profile says `Light approval: not allowed`;
- the limit, such as `3 in 7 days`, is not reached;
- `risk.py` rates the change `low`, so it touches no sign-in, money,
  migration, secret, deployment, pipeline, check or agent file;
- it builds one plan, approved on the main branch before and unchanged since,
  and its review records say `ready to merge` and `low`;
- it changes no other document a person approves, no link and no file that
  cannot be read as text;
- everything is committed, on top of the latest main branch.

Settings, plan and evidence are read from the main branch, never from the
change, so a change cannot allow itself. For the same reason the pipeline runs
the main branch's copy of this script on the change. An agent never merges on
the strength of it. The merge commit carries the line `Light-approval: yes`,
by which the limit counts.

It needs Python 3.10 or later and git, with the whole history. It changes
nothing.

Exit codes: 0 the pipeline may merge; 1 a person approves, with every reason.
With `--evidence`: 0 there is enough; 1 there is not.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from change_size import git  # noqa: E402
from risk import rate  # noqa: E402
from status import status_of  # noqa: E402

NEEDED = 50
SETTINGS = "docs/light-approval.md"
TRAILER = "Light-approval: yes"
SPEC = re.compile(r"^docs/(spec\.md|spec/.+\.md)$")
RECORD = re.compile(r"^docs/reviews/0*(\d+)-(.+?)(?:-round-(\d+))?\.md$")
FREE = re.compile(r"^docs/(lessons\.md$|alerts/)")


def field(text: str, name: str) -> str:
    """Read a line `<name>: <value>`.

    Args:
        text: A document's content.
        name: The name before the colon.

    Returns:
        The value; '' when there is none, or when it is still the template's.
    """
    found = re.search(rf"(?mi)^{re.escape(name)}:[ \t]*(.+?)[ \t]*$", text)
    return found.group(1) if found and "<" not in found.group(1) else ""


def files(project: Path, base: str, folder: str) -> dict[str, str]:
    """Read the documents of a folder as the main branch has them.

    Args:
        project: The project's root folder.
        base: The main branch.
        folder: The folder, from the project's root.

    Returns:
        The content of each Markdown file, by its path.
    """
    # `git grep` prints them all at once; `show` for each would take a process per file.
    found: dict[str, list[str]] = {}
    for line in (git(project, "grep", "-z", "--no-color", "--full-name", "-e", "", base, "--", f"{folder}/*.md") or "").split("\n"):
        path, separator, text = line.partition("\0")
        if separator:
            found.setdefault(path.split(":", 1)[1], []).append(text)
    return {path: "\n".join(lines) + "\n" for path, lines in found.items()}


def evidence(project: Path, base: str) -> tuple[bool, str]:
    """Count what the project's own reviews have shown.

    Args:
        project: The project's root folder.
        base: The main branch.

    Returns:
        Whether it is enough, and one sentence that says what was counted.
    """
    plans: dict[str, tuple[str, bool]] = {}
    missed: list[str] = []
    for path, text in files(project, base, "docs/reviews").items():
        name, date, risk = RECORD.match(path), re.match(r"\d{4}-\d{2}-\d{2}", field(text, "Date")), field(text, "Risk").lower()
        low = risk.startswith("low") and "|" not in risk
        later = field(text, "Found later").lower()
        if low and later.startswith("blocking"):
            when = re.search(r"\d{4}-\d{2}-\d{2}", later)
            missed.append(when.group() if when else "9999-12-31")
        verdict = field(text, "Verdict")
        if name and date and risk and verdict and "|" not in risk + verdict:
            day, was_low = plans.get(name.group(1), ("", False))
            plans[name.group(1)] = (max(day, date.group()), low or was_low)
    last = max(missed, default="")
    counted = [low for day, low in plans.values() if day > last]
    since = f" since a blocking defect was found in a low-risk change ({last})" if last else ""
    return len(counted) >= NEEDED, f"{len(counted)} of the {NEEDED} reviewed plans needed{since}, {sum(counted)} of them rated low"


def settled(plan: str) -> str:
    """Keep the part of a plan that its approval covers.

    Args:
        plan: The plan's content.

    Returns:
        Its text without the ticks, the progress, the status and the cost.
    """
    plan = re.sub(r"(?ms)^## Progress[ \t]*\n.*?(?=^## |\Z)", "", plan)
    plan = re.sub(r"(?m)^(Status|Cost):.*\n", "", plan)
    return re.sub(r"(?m)^(\s*[-*] )\[[ xX]\]", r"\1[ ]", plan).strip()


def about_documents(project: Path, base: str, changes: dict[str, str]) -> list[str]:
    """Hold the change against its plan, its review and what only a person decides.

    Args:
        project: The project's root folder.
        base: The main branch.
        changes: How each file changed, `A`, `M`, `D` or `T`, by its path.

    Returns:
        One reason per problem.
    """
    reasons, latest = [], {}
    for path, how in changes.items():
        record = RECORD.match(path)
        if record and how == "A":
            number, name, turn = record.groups()
            latest[number, name] = max(latest.get((number, name), (0, "")), (int(turn or 1), path))
        elif SPEC.match(path) and how == "M":
            lines = (git(project, "diff", "--unified=0", base, "--", path) or "").splitlines()
            edits = [line[1:] for line in lines if re.match(r"[+-](?!\+\+ |-- )", line)]
            if any(line.strip() and not re.match(r"\W*Proved by:", line) for line in edits):
                reasons.append(f"it changes {path}, beyond a `Proved by:` line")
        elif path.startswith("docs/plans/") and how == "M":
            now = (project / path).read_text(encoding="utf-8", errors="replace")
            if settled(now) != settled(git(project, "show", f"{base}:{path}") or ""):
                reasons.append(f"it changes what was approved in {path}")
        elif path.startswith("docs/") and not FREE.match(path):
            reasons.append(f"it touches {path}, which a person approves")
    if not latest:
        return [*reasons, "it brings no review record in docs/reviews/"]
    for _, path in sorted(latest.values()):
        text = (project / path).read_text(encoding="utf-8", errors="replace")
        for name, expected in (("Verdict", "ready to merge"), ("Risk", "low")):
            if not re.match(rf"(?i){expected}(?![^\s.,;(])(?!\s*\|)", field(text, name)):
                reasons.append(f"{path} does not say `{name}: {expected}`")
    numbers = {number for number, _ in latest}
    plans = [text for path, text in files(project, base, "docs/plans").items()
             if (found := re.match(r"docs/plans/0*(\d+)", path)) and found.group(1) in numbers]
    if len(numbers) != 1 or len(plans) != 1 or not status_of(plans[0]).lower().startswith("approved"):
        reasons.append("it is not the work of one plan that the main branch holds as approved")
    return reasons


def judge(project: Path, base: str) -> list[str]:
    """List why a person has to approve the merge.

    Args:
        project: The project's root folder.
        base: The main branch.

    Returns:
        One reason each; none when the pipeline may merge.
    """
    settings = git(project, "show", f"{base}:{SETTINGS}") or ""
    if status_of(settings).lower() != "on":
        return [f"light approval is not on in {SETTINGS} on the main branch"]
    reasons = []
    limit = re.fullmatch(r"(\d+) in (\d+) days?", field(settings, "Limit"))
    if not field(settings, "Turned on by"):
        reasons.append(f"{SETTINGS} does not say who turned it on")
    if not limit:
        reasons.append(f"{SETTINGS} has no limit of the form `3 in 7 days`")
    else:
        used = (git(project, "log", base, f"--since={limit.group(2)} days ago", "--format=%H", f"--grep=^{TRAILER}$") or "").split()
        if len(used) >= int(limit.group(1)):
            reasons.append(f"the limit is reached: {len(used)} in the last {limit.group(2)} days")
    enough, counted = evidence(project, base)
    if not enough:
        reasons.append(f"not enough evidence yet: {counted}")
    for path, text in files(project, base, ".lintel/profiles").items():
        if re.search(r"(?mi)^\W*Light approval: not allowed", text):
            reasons.append(f"the profile {Path(path).stem} does not allow it")
    tip = (git(project, "rev-parse", f"{base}^{{commit}}") or "").strip()
    if (git(project, "merge-base", "HEAD", base) or "").strip() != tip:
        reasons.append("it is not on top of the latest main branch, so what was checked is not what would be merged")
    if git(project, "status", "--porcelain") != "":
        reasons.append("something is not committed")
    level, why = rate(project, base)
    if level != "low":
        reasons += [f"risk {reason}" for reason in why]
    raw = (git(project, "diff", "--raw", "-z", "--no-renames", base) or "").split("\0")
    changes = {}
    for about, path in zip(raw[::2], raw[1::2]):
        _, mode, _, _, how = about.lstrip(":").split(" ")
        changes[path] = how
        if mode in ("120000", "160000"):
            reasons.append(f"{path} is a link")
    if not changes:
        reasons.append("it changes nothing")
    for line in (git(project, "diff", "--numstat", "-z", "--no-renames", base) or "").split("\0"):
        if line.startswith("-\t-\t"):
            reasons.append(f"{line[4:]} cannot be read as text")
    if any(line.endswith("is a link") for line in reasons):
        return reasons  # never follow one to read a document
    return reasons + about_documents(project, base, changes)


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Say whether a change may be merged without waiting for a person.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--base", help="the main branch, when it is not origin/main, main, origin/master or master")
    parser.add_argument("--evidence", action="store_true", help="only say what the project's reviews have shown so far")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    names = [args.base] if args.base else ["origin/main", "main", "origin/master", "master"]
    base = next((name for name in names if git(project, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}")), None)
    if base is None:
        print("A person approves this merge: the main branch cannot be found")
        return 1
    if args.evidence:
        enough, counted = evidence(project, base)
        print(f"Evidence for light approval: {counted}.")
        return 0 if enough else 1
    reasons = judge(project, base)
    if reasons:
        print("A person approves this merge:")
        print("\n".join(f"  - {reason}" for reason in reasons))
        return 1
    print(f"The pipeline may merge this. End the message of the merge commit with:\n{TRAILER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
