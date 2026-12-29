"""Tests for the starters and for the script that creates a project from one.

What needs Docker or the network runs in .github/workflows/starter.yml.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import new_project  # noqa: E402

STARTER = ROOT / "starters/python-fastapi-postgresql"


def run(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = new_project.main(list(argv))
    return code, out.getvalue()


class StarterTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def test_a_new_project_is_complete_and_passes_the_framework_checks(self) -> None:
        project = self.folder / "corner-shop"
        code, out = run(str(project))
        self.assertEqual(code, 0, out)
        subprocess.run(["git", "-C", str(project), "add", "--all"], check=True)
        for command in ("check.py", "docs_check.py", "spec_check.py", "test_guard.py", "py_docs.py backend/app tools deploy"):
            tool, *paths = command.split()
            result = subprocess.run([sys.executable, f".lintel/tools/{tool}", *paths], cwd=project,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{command}: {result.stdout}{result.stderr}")
        self.assertNotIn("TODO", (project / "AGENTS.md").read_text())
        for path in filter(Path.is_file, project.rglob("*")):
            if ".git" not in path.parts:
                self.assertNotIn("starter-app", path.read_text(encoding="utf-8"), path)
        hooks = subprocess.run(["git", "-C", str(project), "config", "core.hooksPath"], capture_output=True, text=True)
        self.assertEqual(hooks.stdout.strip(), ".githooks")
        self.assertTrue((project / ".githooks/pre-commit").stat().st_mode & 0o100)

    def test_a_request_that_cannot_be_carried_out_changes_nothing(self) -> None:
        mine = self.folder / "mine"
        mine.mkdir()
        (mine / "notes.txt").write_text("keep")
        for argv, reason in (((str(mine),), "not an empty folder"),
                             ((str(self.folder / "Bad_Name"),), "cannot name a project"),
                             ((str(self.folder / "ok"), "--starter", "none"), "no starter named"), ((), "--list")):
            code, out = run(*argv)
            self.assertEqual(code, 2, out)
            self.assertIn(reason, out)
        self.assertEqual(sorted(p.name for p in self.folder.rglob("*")), ["mine", "notes.txt"])

    def test_every_starter_is_listed_and_names_real_profiles(self) -> None:
        _, listed = run("--list")
        for path in ROOT.glob("starters/*/starter.json"):
            about = json.loads(path.read_text())
            self.assertEqual(about["name"], path.parent.name)
            self.assertIn(about["name"], listed)
            new_project.install.validate_selection(about["profiles"], new_project.install.discover([]))

    def test_the_starter_holds_no_brief_spec_or_plan(self) -> None:
        for name in ("brief.md", "spec.md", "spec", "plans", "domain"):
            self.assertFalse((STARTER / "project/docs" / name).exists(), name)

    def test_actions_are_pinned_and_lintel_runs_what_the_starter_runs(self) -> None:
        own = (ROOT / ".github/workflows/starter.yml").read_text()
        flows = [own] + [p.read_text() for p in (STARTER / "project/.github/workflows").glob("*.yml")]
        for uses in re.findall(r"uses: (\S+)", "\n".join(flows)):
            self.assertRegex(uses, r"^\./|@[0-9a-f]{40}$")
        for command in ("uv sync --locked --directory backend", "python3 tools/check.py --full",
                        'python3 tools/rehearse.py image.tar.gz "$GITHUB_SHA"', "docker build --build-arg"):
            for flow in (own, (STARTER / "project/.github/workflows/ci.yml").read_text()):
                self.assertIn(command, flow)


if __name__ == "__main__":
    unittest.main()
