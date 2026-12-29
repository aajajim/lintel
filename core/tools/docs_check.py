"""Check that the README and the architecture document still match the repository.

Usage, from anywhere:
    python .lintel/tools/docs_check.py [project]

The project defaults to the folder that contains `.lintel/`. It reads
`README.md` and `docs/architecture.md` and reports:

- a relative link whose target does not exist;
- a path written in backticks, such as `backend/app/api`, that no longer
  exists (only paths whose first part is a real top-level entry are
  judged, so `application/json` is left alone, and none that git ignores);
- a README that does not point to `docs/architecture.md`;
- an architecture document that is still the template, has no diagram, or
  whose `Map` table is empty;
- a path in the `Map` table that does not exist;
- a folder tracked by git that sits beside a folder listed in the `Map`
  and is not listed itself: the structure grew and the document did not.

It cannot tell whether a sentence is true; the `review` workflow does that.
It changes nothing. It needs Python 3.10 or later and nothing else; git is
used if present, and the last check is skipped without it.

Exit codes: 0 nothing to report; 1 at least one problem; 2 neither document
exists.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

README = "README.md"
ARCHITECTURE = "docs/architecture.md"
SKIPPED_FOLDERS = {"__pycache__", "node_modules"}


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


def without_code_blocks(text: str) -> str:
    """The text with fenced blocks blanked out, line numbers kept.

    Args:
        text: Markdown source.

    Returns:
        The text with every line of a fenced block emptied, so line numbers still match.
    """
    out, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            out.append("")
        else:
            out.append("" if fenced else line)
    return "\n".join(out)


def section(text: str, heading: str) -> str:
    """Give the body of a level-two section.

    Args:
        text: Markdown source.
        heading: The section's title, without the `## `.

    Returns:
        The text between that heading and the next level-two heading, or '' when absent.
    """
    match = re.search(rf"(?ms)^##[ \t]+{re.escape(heading)}[ \t]*\n(.*?)(?=^##[ \t]|\Z)", text)
    return match.group(1) if match else ""


def links(text: str) -> list[tuple[int, str]]:
    """Relative link and image targets, with their line numbers.

    Args:
        text: Markdown source.

    Returns:
        (line number, target) for each link or image that points inside the repository.
    """
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        for target in re.findall(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)", line):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith(("#", "/")):
                continue
            target = target.split("#", 1)[0].split("?", 1)[0]
            if target:
                found.append((number, target))
    return found


def quoted_paths(text: str, project: Path) -> list[tuple[int, str]]:
    """Backticked tokens that claim to be a path inside the repository.

    Args:
        text: Markdown source.
        project: The project's root folder, used to tell a path from other code in backticks.

    Returns:
        (line number, path) for each such token.
    """
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        for token in re.findall(r"`([^`\s]+)`", line):
            token = token.rstrip(".,;:")
            if "/" not in token or re.search(r"[<>*{}$|=:\\\[\]()@%]", token) or token.startswith(("-", "/", "~", "..")):
                continue
            path = PurePosixPath(token[2:] if token.startswith("./") else token)
            if path.parts and (project / path.parts[0]).exists():
                found.append((number, path.as_posix()))
    return found


def map_paths(architecture: str) -> list[str]:
    """Paths listed in the first column of the architecture document's Map table.

    Args:
        architecture: The content of the architecture document.

    Returns:
        The paths in the order of the table; empty when there is no Map table.
    """
    paths = []
    for line in without_code_blocks(section(architecture, "Map")).split("\n"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and cells:
            match = re.fullmatch(r"`([^`]+)`", cells[0])
            if match:
                paths.append(match.group(1).strip().strip("/").removeprefix("./"))
    return paths


def tracked_folders(project: Path) -> set[str] | None:
    """Every folder that holds a file tracked by git; None when git cannot say.

    Args:
        project: The project's root folder.

    Returns:
        Folder paths relative to the project, with forward slashes.
    """
    try:
        result = subprocess.run(["git", "-C", str(project), "ls-files", "-z"], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    folders: set[str] = set()
    for name in result.stdout.decode("utf-8", errors="replace").split("\0"):
        for parent in PurePosixPath(name).parents:
            if parent.as_posix() != ".":
                folders.add(parent.as_posix())
    return folders


def is_ignored(project: Path, path: str) -> bool:
    """Say whether git ignores a path: such a file is there on some machines only, like a log.

    Args:
        project: The project's root folder.
        path: The path, from that folder.

    Returns:
        True when git ignores it.
    """
    done = subprocess.run(["git", "-C", str(project), "check-ignore", "--quiet", path], capture_output=True, check=False)
    return done.returncode == 0


def find_problems(project: Path) -> list[str]:
    """Compare the README and the architecture document with the repository.

    Args:
        project: The project's root folder.

    Returns:
        One message per problem: a document missing or empty, a link or quoted path that leads
        nowhere, a Map row for a folder that is gone, a source folder the Map does not list.
    """
    problems: list[str] = []
    readme, architecture = read(project / README), read(project / ARCHITECTURE)

    for name, text in ((README, readme), (ARCHITECTURE, architecture)):
        if not text.strip():
            problems.append(f"{name}: missing or empty")
            continue
        base = (project / name).parent
        prose = without_code_blocks(text)
        for number, target in links(prose):
            if not (base / target).exists():
                problems.append(f"{name}:{number}: link to {target}, which does not exist")
        for number, path in quoted_paths(prose, project):
            if not (project / path).exists() and not is_ignored(project, path):
                problems.append(f"{name}:{number}: `{path}` does not exist")

    if readme.strip() and ARCHITECTURE not in readme and "architecture.md" not in readme:
        problems.append(f"{README}: does not point to {ARCHITECTURE}")

    if architecture.strip():
        title = re.search(r"(?m)^#[ \t]+(.+)$", architecture)
        if title and "<name>" in title.group(1):
            problems.append(f"{ARCHITECTURE}: still the template; the skeleton or adopt workflow writes it")
            return problems
        if not re.search(r"(?m)^[ \t]*```mermaid\b", architecture):
            problems.append(f"{ARCHITECTURE}: no diagram (a ```mermaid block)")
        listed = map_paths(architecture)
        if not listed:
            problems.append(f"{ARCHITECTURE}: the Map table lists no path")
        for path in listed:
            if not (project / path).exists() and not is_ignored(project, path):
                problems.append(f"{ARCHITECTURE}: Map lists `{path}`, which does not exist")
        folders = tracked_folders(project)
        if folders is not None and listed:
            mapped = {p for p in listed if (project / p).is_dir()}
            parents = {PurePosixPath(p).parent.as_posix() for p in mapped}
            for folder in sorted(folders):
                path = PurePosixPath(folder)
                if path.parent.as_posix() not in parents or folder in mapped:
                    continue
                if path.name.startswith(".") or path.name in SKIPPED_FOLDERS:
                    continue
                if any(m.startswith(folder + "/") for m in mapped):
                    continue  # a listed folder lies inside it
                problems.append(f"{ARCHITECTURE}: `{folder}/` is not in the Map, though folders beside it are")
    return problems


def main(argv: list[str] | None = None) -> int:
    """Run the documents check from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 the documents match, 1 at least one problem, 2 neither document exists.
    """
    parser = argparse.ArgumentParser(description="Check the README and the architecture document against the repository.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    project = parser.parse_args(argv).project.resolve()
    if not (project / README).is_file() and not (project / ARCHITECTURE).is_file():
        print(f"error: {project} has neither {README} nor {ARCHITECTURE}", file=sys.stderr)
        return 2
    problems = find_problems(project)
    if not problems:
        print("README and architecture document match the repository.")
        return 0
    for problem in problems:
        print(f"  {problem}")
    print(f"{len(problems)} problem(s). Correct the document, or the code if the document is right.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
