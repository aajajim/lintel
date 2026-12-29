"""What docs/stability.md promises, held against `stable.json`.

    python tests/test_stability.py write     after adding something on purpose

Something recorded there and missing here breaks projects in use: it needs a
new major version. Something new is added to the file in the same change.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORDED = Path(__file__).with_name("stable.json")


def arguments(script: Path) -> list[str]:
    """List the subcommands and options a script accepts."""
    found = set()
    for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("add_argument", "add_parser"):
            found |= {a.value for a in node.args if isinstance(a, ast.Constant)}
    return sorted(found)


def shape(template: Path) -> list[str]:
    """List the fields, sections and table columns of a document."""
    text = template.read_text(encoding="utf-8")
    fields = re.findall(r"(?m)^([A-Z][\w ]{1,20}:)[ \t]", text)
    tables = [line for line, below in zip(text.split("\n"), text.split("\n")[1:]) if re.match(r"\|[-| :]+\|$", below)]
    return sorted({*fields, *re.findall(r"(?m)^## [^<\n]+$", text), *(re.sub(r"\s+", " ", line) for line in tables)})


def current() -> dict[str, dict[str, list[str]]]:
    """Read from this checkout everything the promise covers."""
    core = ROOT / "core"
    scripts = [*sorted((core / "tools").glob("*.py")), *sorted(ROOT.glob("profiles/*/*/tools/*.py")), ROOT / "scripts/install.py", ROOT / "scripts/new_project.py", ROOT / "scripts/start.py"]
    templates = sorted(p for p in (core / "templates/docs").rglob("*.md")) + sorted((core / "templates/on-demand/docs").rglob("*.md"))
    profiles = [json.loads(p.read_text(encoding="utf-8")) for p in ROOT.glob("profiles/**/profile.json")]
    stages = {s for p in ROOT.glob("profiles/**/PROFILE.md") for s in re.findall(r"(?m)^## (At \w+)$", p.read_text(encoding="utf-8"))}
    return {
        "commands": {(f".lintel/tools/{p.name}" if p.parent.name == "tools" else p.relative_to(ROOT).as_posix()): arguments(p) for p in scripts},
        "documents": {p.relative_to(core / "templates").as_posix(): shape(p) for p in templates},
        "names": {
            "workflows": sorted(p.parent.name for p in ROOT.glob("**/workflows/*/SKILL.md")),
            "agents": sorted(p.stem for p in (core / "agents").glob("*.md")),
            "profiles": sorted(p.parent.relative_to(ROOT / "profiles").as_posix() for p in ROOT.glob("profiles/**/profile.json")),
            "profile fields": sorted(set.intersection(*(set(p) for p in profiles))),
            "profile sections": sorted(stages),
        },
    }


class StabilityTests(unittest.TestCase):
    def test_nothing_promised_is_gone_and_nothing_new_is_unrecorded(self) -> None:
        recorded, now = json.loads(RECORDED.read_text(encoding="utf-8")), current()
        for kind in recorded:
            for name, items in recorded[kind].items():
                gone = set(items) - set(now[kind].get(name, [])) if name in now[kind] else {"all of it"}
                self.assertEqual(gone, set(), f"{name}: gone, but promised in docs/stability.md. It needs a new major version")
        self.assertEqual(recorded, now, "something new: run `python tests/test_stability.py write` to promise it")

    def test_the_guide_names_every_kind(self) -> None:
        guide = (ROOT / "docs/stability.md").read_text(encoding="utf-8")
        for word in ("workflows", "commands", "documents", "profile.json", "At <stage>", "identifiers"):
            self.assertIn(word, guide)


if __name__ == "__main__":
    if sys.argv[1:] == ["write"]:
        RECORDED.write_text(json.dumps(current(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        unittest.main()
