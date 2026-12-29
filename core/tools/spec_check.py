"""Check that the spec, the plans and the tests still agree with each other.

Usage, from anywhere:
    python .lintel/tools/spec_check.py [project]            what is approved; part of the check command
    python .lintel/tools/spec_check.py [project] --drafts   drafts too, before asking for approval

The project defaults to the folder that contains `.lintel/`. It reads
`docs/spec.md` or `docs/spec/`, `docs/domain/rules.md`, `docs/plans/` and
`docs/changes/`, and reports:

- a criterion identifier defined twice;
- in a split spec, an area missing from the index or without its file, and
  a criterion that uses another area's prefix;
- a slice that names a criterion the spec does not define, and a criterion
  in no slice that has no `Proved by:` line either;
- a business rule (`BR-n`) cited in the spec and absent from the rules;
- a service target (`ST-n`) defined twice, or without an alert: its `Alert`
  column names the file of a rule that exists and names it, or `not yet`;
- a `Proved by:` line naming a test file, or a test in it, that does not
  exist;
- a plan or a change that cites a criterion no document defines or that was
  removed, and a criterion a plan claims that none of its tasks covers;
- what `screens.py` finds wrong in `docs/screens/`;
- a criterion a plan claims that its test book neither tries nor leaves out
  with a reason.

A plan that is done is history and is not judged. A document still in draft
is judged with `--drafts` only, so that work in progress can be committed.
It compares identifiers and names, not meaning: two criteria that contradict
each other in words are for the `spec` and `review` workflows to find.
It changes nothing. It needs Python 3.10 or later and nothing else.

Exit codes: 0 nothing to report; 1 at least one problem; 2 there is no spec.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from docs_check import without_code_blocks  # noqa: E402
from screens import problems as screen_problems  # noqa: E402
from status import AC, cited, read, read_book, section, status_of, table_rows  # noqa: E402

RULE = r"\bBR-\d+\b"
TEST_FILE = r"[\w@./\\-]+\.(?:py|tsx?|jsx?|mjs|cjs|java|kt|cs|go|rb|rs|php|swift|scala|sql|feature|sh)\b"
SKIPPED_FOLDERS = {".git", ".lintel", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}


def approved(text: str) -> bool:
    """Whether a document is approved, going by its `Status:` line.

    Args:
        text: The document's content.

    Returns:
        True when the status starts with `approved`.
    """
    return status_of(text).lower().startswith("approved")


def criteria_in(text: str) -> list[dict]:
    """Read the criteria a spec file defines.

    Args:
        text: The file's content, fenced blocks blanked out.

    Returns:
        One entry per definition, in order: `id`, the `line` number, whether it was `removed`, and
        `proof`, what follows `Proved by:`, or None when there is no such line.
    """
    found: list[dict] = []
    proving = False
    for number, line in enumerate(text.split("\n"), 1):
        start = re.match(rf"\s*[-*]\s*\**({AC})\**\s*[:.]", line)
        if start:
            proving = False
            if "<condition>" not in line:  # not the template's example
                found.append({"id": start.group(1), "line": number, "removed": False, "proof": None})
        elif not line.strip() or re.match(r"#|\s*[-*]\s", line):
            proving = False
            if line.startswith("#"):
                continue
        if not found or number < found[-1]["line"]:
            continue
        proof = re.match(r"\s*Proved by:\s*(.*)", line)
        if proof:
            found[-1]["proof"], proving = proof.group(1).strip(), True
        elif proving:
            found[-1]["proof"] += " " + line.strip()
        elif (start or line.startswith(" ")) and re.search(r"(?i)\bremoved by change\b", line):
            found[-1]["removed"] = True
    return found


def find_file(project: Path, name: str) -> Path | None:
    """Find a test file named in a document.

    Args:
        project: The project's root folder.
        name: The path as written: from the root, or from a folder such as `backend/`.

    Returns:
        The file, or None when no such file exists.
    """
    name = name.replace("\\", "/").removeprefix("./")
    if (project / name).is_file():
        return project / name
    for path in project.rglob(Path(name).name):
        rel = path.relative_to(project)
        if path.is_file() and not SKIPPED_FOLDERS & set(rel.parts) and f"/{rel.as_posix()}".endswith(f"/{name}"):
            return path
    return None


def proof_problems(project: Path, proof: str) -> list[str]:
    """Compare a `Proved by:` line with the tests that exist.

    Args:
        project: The project's root folder.
        proof: What the line says after `Proved by:`.

    Returns:
        One message per file or test that is not there. A proof that names no file, such as `none`
        or a manual check, gives none.
    """
    problems = []
    for match in re.finditer(rf"({TEST_FILE})((?:::[\w$]+)*)", proof):
        path = find_file(project, match.group(1))
        if path is None:
            problems.append(f"names {match.group(1)}, which does not exist")
            continue
        test = match.group(2).rpartition("::")[2]
        if test and not re.search(rf"\b{re.escape(test)}\b", read(path)):
            problems.append(f"names {test}, which is not in {match.group(1)}")
    return problems


def target_problems(project: Path, index: str, name: str) -> list[str]:
    """Compare the spec's service targets with the alert rules.

    Args:
        project: The project's root folder.
        index: The spec's main file, fenced blocks blanked out.
        name: Its path, to begin each message with.

    Returns:
        One message per problem.
    """
    problems, seen = [], set()
    for cells in table_rows(section(index, "Service targets")):
        ident = cells[0].strip("`* ")
        if not re.fullmatch(r"ST-\d+", ident):
            continue
        if ident in seen:
            problems.append(f"{name}: {ident} is defined twice")
        seen.add(ident)
        alert = cells[3] if len(cells) > 3 else ""
        if alert.lower().strip("`* ") == "not yet":
            continue
        file = re.search(r"[\w@.-]+(?:/[\w@.-]+)+|[\w@-]+\.\w+", alert)
        if file is None:
            problems.append(f"{name}: {ident} has no alert; name the file of its rule, or write `not yet`")
        elif not (project / file.group()).is_file():
            problems.append(f"{name}: the alert of {ident} is in {file.group()}, which does not exist")
        elif not re.search(rf"\b{ident}\b", read(project / file.group())):
            problems.append(f"{name}: {file.group()} does not name {ident}")
    return problems


def spec_problems(project: Path, drafts: bool) -> tuple[list[str], set[str], set[str]]:
    """Check the spec against itself, the business rules and the tests.

    Args:
        project: The project's root folder.
        drafts: Whether to judge what is not approved yet.

    Returns:
        The problems, the identifiers the spec defines, and those among them that were removed.
    """
    problems: list[str] = []
    folder = project / "docs" / "spec"
    index_path = folder / "README.md" if folder.is_dir() else project / "docs" / "spec.md"
    index = without_code_blocks(read(index_path))
    paths = sorted(folder.glob("*.md")) if folder.is_dir() else [index_path]
    texts = {p.relative_to(project).as_posix(): without_code_blocks(read(p)) for p in paths}
    index_name = index_path.relative_to(project).as_posix()

    areas: dict[str, str] = {}
    if folder.is_dir():
        for cells in table_rows(section(index, "Areas")):
            if len(cells) >= 3 and "<" not in cells[1] + cells[2]:
                name = cells[1].strip("` ")
                areas[name] = cells[2].strip("` ")
                if name not in texts and (drafts or not cells[3:] or not cells[3].lower().startswith("draft")):
                    problems.append(f"{index_name}: lists {name}, which does not exist")
        for name in texts:
            if name != index_name and name not in areas:
                problems.append(f"{name}: this area is not in the table of {index_name}")

    defined: dict[str, str] = {}
    removed: set[str] = set()
    in_slices = {i for cells in table_rows(section(index, "Slices")) if len(cells) >= 3 for i in cited(cells[2])}
    rules = set(re.findall(rf"(?m)^#+\s*({RULE})", read(project / "docs" / "domain" / "rules.md")))
    for name, text in texts.items():
        judged = drafts or approved(text)
        for criterion in criteria_in(text):
            ident, where = criterion["id"], f"{name}:{criterion['line']}"
            if ident in defined:
                problems.append(f"{where}: {ident} is already defined at {defined[ident]}")
                continue
            defined[ident] = where
            if criterion["removed"]:
                removed.add(ident)
                continue
            prefix = ident.split("-")[1] if ident.count("-") == 2 else ""
            if prefix and name in areas and areas[name] != prefix:
                problems.append(f"{where}: {ident} is in the area whose prefix is {areas[name]}")
            if not judged:
                continue
            if ident not in in_slices and criterion["proof"] is None:
                problems.append(f"{where}: {ident} is in no slice")
            problems += [f"{where}: `Proved by:` of {ident} {p}" for p in proof_problems(project, criterion["proof"] or "")]
        if judged:
            for number, line in enumerate(text.split("\n"), 1):
                problems += [f"{name}:{number}: {rule} is not in docs/domain/rules.md"
                             for rule in sorted(set(re.findall(RULE, line)) - rules)]
    if drafts or approved(index):
        problems += target_problems(project, index, index_name)
        for ident in sorted(in_slices - set(defined)):
            problems.append(f"{index_name}: a slice names {ident}, which the spec does not define")
        for ident in sorted(in_slices & removed):
            problems.append(f"{index_name}: a slice names {ident}, which was removed")
    return problems, set(defined), removed


def work_problems(project: Path, drafts: bool, defined: set[str], removed: set[str]) -> list[str]:
    """Check the plans, their test books, the changes and the screens against the criteria.

    Args:
        project: The project's root folder.
        drafts: Whether to judge what is not approved yet.
        defined: The identifiers the spec defines.
        removed: Those among them that were removed.

    Returns:
        One message per problem.
    """
    problems: list[str] = []
    known = set(defined)
    for path in sorted((project / "docs" / "changes").glob("*.md")):
        text, name = read(path), path.relative_to(project).as_posix()
        # An extension's criteria live in its change document until they join the spec.
        for ids in re.findall(r"(?m)^\s*[-*]\s*\**Adds:?\**:?(.*)$", text):
            known |= cited(ids.split("WHEN")[0])
        known |= {c["id"] for c in criteria_in(text)}
        if drafts or approved(text):
            for ids in re.findall(r"(?m)^\s*[-*]\s*\**(?:Changes|Removes):?\**:?(.*)$", text):
                problems += [f"{name}: cites {i}, which the spec does not define"
                             for i in sorted(cited(re.split(r",? from ", ids)[0]) - defined)]
    for path in sorted((project / "docs" / "plans").glob("*.md")):
        text, name = without_code_blocks(read(path)), path.relative_to(project).as_posix()
        status = status_of(text).lower()
        if path.stem.startswith("0000") or not (approved(text) or drafts and not status.startswith(("done", "needs"))):
            continue
        tasks = cited(section(text, "Tasks"))
        header = re.search(r"(?ms)^Criteria:(.*?)(?=^\w[\w ]*:|^\s*$|^#|\Z)", text)
        claimed = cited(header.group(1)) if header else set()
        problems += [f"{name}: cites {i}, which no spec or change defines" for i in sorted((tasks | claimed) - known)]
        # A rework plan names a removed criterion to remove its code; only claiming to satisfy one is wrong.
        problems += [f"{name}: claims {i}, which was removed" for i in sorted(claimed & removed)]
        problems += [f"{name}: claims {i}, which no task covers" for i in sorted((claimed & known) - removed - tasks)]
        book = read_book(project, text)
        if book and book["error"]:
            problems.append(f"{book['folder']}/scenarios.json: {book['error']}")
        elif book and book["total"]:
            problems += [f"{book['folder']}/scenarios.json: {i} is neither tried nor under `not_tried`"
                         for i in sorted((claimed & known) - removed - book["ids"])]
    screens = project / "docs" / "screens" / "README.md"
    if screens.is_file() and (drafts or approved(read(screens))):
        problems += screen_problems(project, known)
    return problems


def main(argv: list[str] | None = None) -> int:
    """Run the check from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 the documents agree, 1 at least one problem, 2 there is no spec.
    """
    parser = argparse.ArgumentParser(description="Check that the spec, the plans and the tests agree.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--drafts", action="store_true", help="judge documents that are not approved yet too")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    if not (project / "docs" / "spec.md").is_file() and not (project / "docs" / "spec").is_dir():
        print(f"error: {project} has neither docs/spec.md nor docs/spec/", file=sys.stderr)
        return 2
    problems, defined, removed = spec_problems(project, args.drafts)
    problems += work_problems(project, args.drafts, defined, removed)
    if not problems:
        print(f"Spec, plans and tests agree on {len(defined - removed)} criteria.")
        return 0
    for problem in problems:
        print(f"  {problem}")
    print(f"{len(problems)} problem(s). Correct the document that is wrong; never renumber a criterion.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
