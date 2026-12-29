"""Fail when a release has no component list or no signed build record.

Usage, from anywhere:
    python .lintel/tools/build_records.py [project] [--since <version>]

`docs/compliance/builders` names whose signature counts, one key per line, in
the form of an SSH `allowed_signers` file:

    build namespaces="build-record" ssh-ed25519 AAAA... build

Each row of `docs/release-log.md` needs a folder `docs/compliance/builds/<version>/`
with three files: `components.json` (what is in the build, CycloneDX or SPDX),
`record.json` (an in-toto statement: what was built, from which commit, by which
run) and `record.json.sig`. The signature must hold, the record must carry the
sha256 of the list and of the build, and its commit must be in this repository
and, when the version is tagged, be the tagged one.

`--since` leaves out the releases above that version, made before the profile
was adopted. It needs the whole history (in CI, not a shallow clone), git, `ssh-keygen` and Python 3.10 or later.

Exit codes: 0 every release has both; 1 one does not, or no builder is named.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

FILES = ("components.json", "record.json", "record.json.sig")


def releases(project: Path) -> list[str]:
    """Read the versions released.

    Args:
        project: The project's root folder.

    Returns:
        The versions of `docs/release-log.md`, in the order of its rows.
    """
    log = project / "docs" / "release-log.md"
    rows = re.findall(r"(?m)^\|([^|\n]*)\|", log.read_text(encoding="utf-8")) if log.is_file() else []
    cells = [cell.strip(" `*") for cell in rows]
    return [cell for cell in cells if cell and cell.lower() != "version" and not re.fullmatch(r":?-+:?", cell)]


def commit_of(project: Path, name: str) -> str:
    """Find the commit a name stands for.

    Args:
        project: The project's root folder.
        name: A commit, or a tag as `refs/tags/<name>`.

    Returns:
        Its sha, or '' when there is none.
    """
    done = subprocess.run(["git", "-C", str(project), "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}"],
                          capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def problems(project: Path, version: str) -> list[str]:
    """Check what is on file for one release.

    Args:
        project: The project's root folder.
        version: The version, as the release log writes it.

    Returns:
        One message per problem.
    """
    if not re.fullmatch(r"[\w][\w.+-]*", version):
        return ["is not a version that can name a folder"]
    folder = project / "docs" / "compliance" / "builds" / version
    missing = [name for name in FILES if not (folder / name).is_file()]
    if missing:
        return [f"{', '.join(missing)} missing in {folder.relative_to(project).as_posix()}"]
    text = (folder / "record.json").read_bytes()
    signed = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(project / "docs/compliance/builders"), "-I", "build",
                             "-n", "build-record", "-s", str(folder / "record.json.sig")], input=text, capture_output=True)
    if signed.returncode != 0:
        return ["the record is not signed by a builder that docs/compliance/builders names"]
    try:
        record = json.loads(text)
        digests = {subject["name"]: subject["digest"]["sha256"] for subject in record["subject"]}
        commit = record["predicate"]["buildDefinition"]["resolvedDependencies"][0]["digest"]["gitCommit"]
    except (ValueError, KeyError, IndexError, TypeError):
        return ["the record is not an in-toto statement with a build, a component list and a commit"]
    found = []
    # Line endings are compared as written: .gitattributes must leave these files alone.
    if digests.get("components.json") != hashlib.sha256((folder / "components.json").read_bytes()).hexdigest():
        found.append("components.json is not the list the record was signed for")
    if len(digests) < 2:
        found.append("the record names no build beside the component list")
    if not commit_of(project, str(commit)):
        found.append(f"its commit {str(commit)[:12]} is not in this repository, or this clone is shallow")
    else:
        for tag in (version, f"v{version}"):
            if commit_of(project, f"refs/tags/{tag}") not in ("", commit):
                found.append(f"it was built from {str(commit)[:12]}, which is not the commit tagged {tag}")
    return found


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Check that each release has a component list and a signed build record.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--since", help="the first release that needs them")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    builders = project / "docs" / "compliance" / "builders"
    if not builders.is_file() or not re.search(r"(?m)^build .*\b(ssh|sk|ecdsa)-\S+ \S+", builders.read_text(encoding="utf-8")):
        print("docs/compliance/builders names no key that signs the builds, so no build record can be verified")
        return 1
    versions = releases(project)
    if args.since:
        if args.since not in versions:
            print(f"--since: {args.since} is not in docs/release-log.md")
            return 1
        versions = versions[versions.index(args.since):]
    found = [f"{version}: {problem}" for version in versions for problem in problems(project, version)]
    print("\n".join(f"  {line}" for line in found) if found else f"{len(versions)} release(s), each with a component list and a signed record.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
