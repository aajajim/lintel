"""Rate how much a change can hurt, from the files it touches and its size.

Usage, from anywhere:
    python .lintel/tools/risk.py [project] [--base REF]

It compares the working tree with a base commit, chosen as
`change_size.py` chooses it, and prints a level with every reason for it:

- `high`: the change touches sign-in and permissions, money, a database
  migration, secrets, deployment, CI or the check command, what instructs
  or limits the agents, a path marked `Human reads` in `docs/architecture.md`, or it
  weakens a test, declared or not;
- `medium`: it adds or changes a dependency or a setting, touches an
  integration, or changes more than 200 lines of logic;
- `low`: none of these.

The level goes in the review record. A person approves every merge, whatever
the level, unless the project turned on light approval for some of those rated
low: see `approval.py`.

Names are all it reads: money handled in a file called `utils` is not
seen. That is what the `Human reads` column of the architecture is for.

It needs Python 3.10 or later and git. It changes nothing.

Exit code: always 0; `unknown` when git cannot tell what changed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from change_size import TEST_PATH, find_base, git, measure  # noqa: E402
from docs_check import read, section, without_code_blocks  # noqa: E402
from test_guard import examine  # noqa: E402

LARGE = 200
HIGH = {
    "sign-in and permissions": r"auth|login|logout|signin|signup|sso|oauth|saml|jwt|session|password|credential|permission|role|acl|access",
    "money": r"money|payment|billing|invoice|price|pricing|refund|checkout|payout|ledger|tax|currency|fee",
    "a database migration": r"migration|migrate|alembic|flyway|liquibase",
    "secrets and encryption": r"secret|crypto|encryption|vault|keystore|certificate",
    "deployment": r"deploy|deployment|dockerfile|terraform|helm|k8s|kubernetes|ansible|infra",
}
# A root document in capitals, other than the usual ones, is what one coding tool or another reads first.
AGENTS = re.compile(r"^(?!(README|CHANGELOG|CONTRIBUTING|SECURITY|LICENSE|NOTICE|SUPPORT|AUTHORS)\.)[A-Z]+\.md$|(^|/)(AGENTS\.md|SKILL\.md)$"
                    r"|^\.mcp\.json$|^\.lintel/|^docs/light-approval\.md$|^\.[a-z]+/(agents?|skills|commands|hooks|settings[^/]*)(/|$)")
PIPELINE = re.compile(r"^\.github/|^\.gitlab-ci\.yml$|^bitbucket-pipelines\.yml$|^Jenkinsfile$|^\.(githooks|husky)/|(^|/)\.gitattributes$|^\.pre-commit-config\.yaml$"
                      r"|(^|/)(check|precommit|pre-commit)(\.(py|sh|ps1|m?js|ts))?$|(^|/)([Mm]akefile|[Jj]ustfile|noxfile\.py|tox\.ini)$")
DEPENDENCY = re.compile(r"(^|/)(requirements[^/]*\.(txt|in)|pyproject\.toml|uv\.lock|poetry\.lock|package(-lock)?\.json|pnpm-lock\.yaml|yarn\.lock"
                        r"|pom\.xml|build\.gradle(\.kts)?|go\.(mod|sum)|Cargo\.(toml|lock)|Gemfile(\.lock)?|composer\.(json|lock)|[^/]+\.csproj)$")
SETTING = re.compile(r"(^|/)(config|settings)(/|\.[a-z]+$)|(^|/)\.env|\.(ini|cfg|toml|ya?ml)$")
INTEGRATION = re.compile(r"(^|/)(adapters?|integrations?|clients?|gateways?|webhooks?)(/|\.)")


def words_in(path: str) -> set[str]:
    """Split a path into the words it is made of.

    Args:
        path: A path with forward slashes, such as `src/billing/InvoiceService.ts`.

    Returns:
        The words in lower case, each also without a final `s`: `billing`, `invoice`, `service`.
    """
    words = {w.lower() for w in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", path)}
    return words | {w[:-1] for w in words if w.endswith("s")}


def read_by_people(project: Path, base: str) -> list[str]:
    """Read the paths whose every change a person reads line by line.

    Args:
        project: The project's root folder.
        base: The commit the change starts from: a change that removes a mark still counts.

    Returns:
        The paths marked `yes` under `Human reads` in the Map of `docs/architecture.md`, before or after the change.
    """
    paths, column = [], None
    maps = [read(project / "docs" / "architecture.md"), git(project, "show", f"{base}:docs/architecture.md") or ""]
    for line in "\n".join(without_code_blocks(section(text, "Map")) for text in maps).split("\n"):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "Human reads" in cells:
            column = cells.index("Human reads")
        elif column is not None and len(cells) > column and re.match(r"(?i)\W*yes\b", cells[column]):
            paths.append(cells[0].strip("`").strip("/").removeprefix("./"))
    return paths


def rate(project: Path, base: str) -> tuple[str, list[str]]:
    """Rate a change.

    Args:
        project: The project's root folder.
        base: The commit to compare the working tree with.

    Returns:
        The level, `high`, `medium` or `low`, and one sentence per reason.
    """
    names = (git(project, "diff", "--name-only", "--no-renames", base) or "").splitlines()
    names += (git(project, "ls-files", "--others", "--exclude-standard") or "").splitlines()
    marked = read_by_people(project, base)
    try:
        tool_settings = set(json.loads(read(project / ".lintel" / "manifest.json"))["required_settings"])
    except (ValueError, KeyError, TypeError):
        tool_settings = set()
    high: dict[str, list[str]] = {}
    medium: dict[str, list[str]] = {}
    for path in sorted(set(names)):
        if AGENTS.search(path) or path in tool_settings:
            high.setdefault("what instructs or limits the agents", []).append(path)
        if PIPELINE.search(path):
            high.setdefault("the CI pipeline or the check command", []).append(path)
        if any(path == m or path.startswith(m + "/") for m in marked if m):
            high.setdefault("a path marked `Human reads`", []).append(path)
        if path.startswith("docs/") or TEST_PATH.search(path):
            continue
        words = words_in(path)
        for subject, pattern in HIGH.items():
            if words & set(pattern.split("|")):
                high.setdefault(subject, []).append(path)
        for subject, rule in (("a dependency", DEPENDENCY), ("a setting", SETTING), ("an integration", INTEGRATION)):
            if rule.search(path):
                medium.setdefault(subject, []).append(path)
                break
    reasons = [f"high: touches {subject}: {', '.join(paths[:3])}{' and others' if len(paths) > 3 else ''}"
               for subject, paths in high.items()]
    weakened = {path for path, _ in examine(project, base)[0]}
    if weakened:
        reasons.append(f"high: removes or weakens a test: {', '.join(sorted(weakened)[:3])}")
    level = "high" if reasons else "low"
    reasons += [f"medium: touches {subject}: {', '.join(paths[:3])}{' and others' if len(paths) > 3 else ''}"
                for subject, paths in medium.items()]
    lines = sum(weight for _, weight in measure(project, base)[0])
    if lines > LARGE:
        reasons.append(f"medium: changes {lines} lines of logic, over {LARGE}")
    if level == "low" and reasons:
        level = "medium"
    return level, reasons


def main(argv: list[str] | None = None) -> int:
    """Rate the change from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code, always 0.
    """
    parser = argparse.ArgumentParser(description="Rate the risk of a change.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--base", help="commit, branch or tag to compare the working tree with")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    base = find_base(project, args.base)
    if base is None:
        print("Risk: unknown. No git history to compare with.")
        return 0
    level, reasons = rate(project, base)
    print(f"Risk: {level}")
    for reason in reasons or ["no sensitive path, dependency or setting, and a small change"]:
        print(f"  {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
