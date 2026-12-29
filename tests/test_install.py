"""Tests for the installer and for the files the framework ships.

Run from the repository root:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


install = load("install", ROOT / "scripts" / "install.py")
trailers = load(
    "check_commit_trailers",
    ROOT / "profiles/rigor/regulated/tools/check_commit_trailers.py",
)

UAT = ROOT / "core/tools"
uat_book = load("uat_book", UAT / "uat_book.py")
uat_results = load("uat_results", UAT / "uat_results.py")

FULL = (
    "frontend/angular,backend/python-fastapi,database/postgresql,storage/s3,"
    "auth/oidc,reporting/power-bi,rigor/regulated,delivery/staged-release,"
    "pattern/bitemporal,pattern/append-only,"
    "pattern/outbox,pattern/row-level-security,pattern/dynamic-fields"
)


def run(*argv: str) -> tuple[int, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = install.main([str(a) for a in argv])
    return code, out.getvalue() + err.getvalue()


class InstallerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def manifest(self) -> dict:
        return json.loads((self.project / ".lintel/manifest.json").read_text())

    def test_fresh_install_with_full_selection(self) -> None:
        code, out = run(self.project, "--profiles", FULL)
        self.assertEqual(code, 0, out)
        for rel in (
            "AGENTS.md",
            "docs/brief.md",
            "docs/domain/invariants.md",
            "docs/integrations/0000-template.md",
            ".lintel/lifecycle.md",
            ".lintel/catalogue.md",
            ".lintel/profiles/frontend-angular.md",
            ".lintel/profiles/rigor-regulated.md",
            ".lintel/profiles/pattern-outbox.md",
            "docs/compliance/data-classification.md",
            ".lintel/tools/check_commit_trailers.py",
            ".claude/skills/domain/SKILL.md",
            ".claude/skills/compliance/SKILL.md",
            ".claude/skills/release/SKILL.md",
            ".agents/skills/accept/SKILL.md",
            ".claude/skills/hotfix/SKILL.md",
            ".lintel/profiles/delivery-staged-release.md",
            "docs/environments.md",
            "docs/releases/0000-template.md",
            ".lintel/tools/uat_book.py",
            ".lintel/tools/uat_results.py",
            ".agents/skills/integrate/SKILL.md",
            ".claude/agents/builder.md",
            ".kilo/agents/reviewer.md",
        ):
            self.assertTrue((self.project / rel).is_file(), rel)
        ids = [p["id"] for p in self.manifest()["profiles"]]
        self.assertEqual(len(ids), 13)
        self.assertIn("frontend/angular", ids)

    def test_second_run_changes_nothing(self) -> None:
        run(self.project, "--profiles", FULL)
        before = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        code, out = run(self.project)
        self.assertEqual(code, 0, out)
        after = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        self.assertIn("0 project file(s) created, 0 framework file(s) written, 0 removed", out)

    def test_project_files_kept_and_framework_files_restored(self) -> None:
        run(self.project, "--profiles", "backend/python-fastapi")
        (self.project / "docs/brief.md").write_text("mine")
        (self.project / ".lintel/lifecycle.md").write_text("edited")
        run(self.project)
        self.assertEqual((self.project / "docs/brief.md").read_text(), "mine")
        self.assertNotEqual((self.project / ".lintel/lifecycle.md").read_text(), "edited")

    def test_default_rigor_and_delivery(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        ids = [p["id"] for p in self.manifest()["profiles"]]
        self.assertIn("rigor/standard", ids)
        self.assertIn("delivery/continuous", ids)
        self.assertFalse((self.project / ".claude/skills/release").exists())
        self.assertFalse((self.project / ".claude/skills/compliance").exists())
        self.assertFalse((self.project / "docs/compliance").exists())

    def test_two_profiles_in_one_slot_are_refused(self) -> None:
        code, out = run(self.project, "--profiles", "frontend/angular,frontend/react-ts")
        self.assertEqual(code, 2)
        self.assertIn("only one frontend profile", out)
        self.assertFalse((self.project / ".lintel/manifest.json").exists())

    def test_unknown_profile_is_refused(self) -> None:
        code, out = run(self.project, "--profiles", "frontend/elm")
        self.assertEqual(code, 2)
        self.assertIn("unknown profile", out)

    def test_add_then_remove_a_pattern(self) -> None:
        run(self.project, "--profiles", "database/postgresql")
        doc = self.project / ".lintel/profiles/pattern-outbox.md"
        self.assertFalse(doc.exists())
        code, out = run(self.project, "--add", "pattern/outbox")
        self.assertEqual(code, 0, out)
        self.assertTrue(doc.is_file())
        code, out = run(self.project, "--remove", "pattern/outbox")
        self.assertEqual(code, 0, out)
        self.assertFalse(doc.exists())

    def test_switching_a_slot_removes_the_old_profile(self) -> None:
        run(self.project, "--profiles", "frontend/react-ts")
        run(self.project, "--profiles", "frontend/angular")
        profiles = self.project / ".lintel/profiles"
        self.assertTrue((profiles / "frontend-angular.md").is_file())
        self.assertFalse((profiles / "frontend-react-ts.md").exists())

    def test_moving_to_standard_removes_the_compliance_workflow(self) -> None:
        run(self.project, "--profiles", "rigor/regulated")
        self.assertTrue((self.project / ".claude/skills/compliance/SKILL.md").is_file())
        run(self.project, "--profiles", "rigor/standard")
        self.assertFalse((self.project / ".claude/skills/compliance").exists())
        # project-owned compliance documents are never deleted
        self.assertTrue((self.project / "docs/compliance/data-classification.md").is_file())

    def test_moving_to_staged_release_and_back(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        code, out = run(self.project, "--remove", "delivery/continuous", "--add", "delivery/staged-release")
        self.assertEqual(code, 0, out)
        tool = self.project / ".lintel/tools/uat_book.py"
        self.assertTrue(tool.is_file())
        tool.write_text("edited")
        run(self.project)
        self.assertNotEqual(tool.read_text(), "edited", "framework tools are restored on update")
        run(self.project, "--remove", "delivery/staged-release")
        self.assertTrue(tool.is_file(), "every project has it")
        self.assertFalse((self.project / ".claude/skills/accept").exists())
        self.assertTrue((self.project / "docs/environments.md").is_file(), "project files are kept")

    def test_adding_to_a_single_choice_group_replaces(self) -> None:
        run(self.project, "--profiles", "frontend/react-ts,database/sqlite")
        code, out = run(self.project, "--add", "delivery/staged-release,frontend/angular,rigor/regulated")
        self.assertEqual(code, 0, out)
        ids = [p["id"] for p in self.manifest()["profiles"]]
        self.assertIn("delivery/staged-release", ids)
        self.assertNotIn("delivery/continuous", ids)
        self.assertIn("frontend/angular", ids)
        self.assertNotIn("frontend/react-ts", ids)
        self.assertIn("rigor/regulated", ids)
        self.assertNotIn("rigor/standard", ids)
        self.assertIn("database/sqlite", ids)
        self.assertIn("replaced delivery/continuous by delivery/staged-release", out)
        self.assertTrue((self.project / ".claude/skills/release/SKILL.md").is_file())

    def test_several_patterns_coexist(self) -> None:
        run(self.project, "--profiles", "database/postgresql")
        code, out = run(self.project, "--add", "pattern/outbox")
        code, out = run(self.project, "--add", "pattern/bitemporal,pattern/append-only")
        self.assertEqual(code, 0, out)
        ids = [p["id"] for p in self.manifest()["profiles"]]
        for pattern in ("pattern/outbox", "pattern/bitemporal", "pattern/append-only"):
            self.assertIn(pattern, ids)

    def test_two_delivery_profiles_are_refused(self) -> None:
        code, out = run(self.project, "--profiles", "delivery/continuous,delivery/staged-release")
        self.assertEqual(code, 2)
        self.assertIn("only one delivery profile", out)

    def test_existing_unmanaged_file_is_not_replaced(self) -> None:
        mine = self.project / ".claude/skills/plan/SKILL.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("my own plan skill")
        code, out = run(self.project, "--profiles", "database/sqlite")
        self.assertEqual(code, 0, out)
        self.assertEqual(mine.read_text(), "my own plan skill")
        self.assertIn("kept     .claude/skills/plan/SKILL.md", out)
        self.assertNotIn(".claude/skills/plan/SKILL.md", self.manifest()["managed"])

    def test_tools_selection_is_remembered(self) -> None:
        run(self.project, "--profiles", "database/sqlite", "--tools", "claude")
        self.assertFalse((self.project / ".kilo").exists())
        run(self.project)
        self.assertFalse((self.project / ".kilo").exists())
        self.assertEqual(self.manifest()["tools"], ["claude"])

    def test_external_profile_directory(self) -> None:
        with tempfile.TemporaryDirectory() as ext:
            folder = Path(ext) / "frontend" / "vue"
            folder.mkdir(parents=True)
            (folder / "profile.json").write_text(json.dumps({
                "name": "vue", "kind": "stack", "slot": "frontend", "version": "1.0.0",
                "summary": "Vue", "use_when": "Testing external profiles.",
            }))
            (folder / "PROFILE.md").write_text("# Front end: Vue\n")
            code, out = run(self.project, "--profiles", "frontend/vue", "--profile-dir", ext)
            self.assertEqual(code, 0, out)
            self.assertTrue((self.project / ".lintel/profiles/frontend-vue.md").is_file())
            entry = [p for p in self.manifest()["profiles"] if p["id"] == "frontend/vue"][0]
            self.assertNotEqual(entry["source"], "builtin")
            # the directory is remembered for later updates
            code, out = run(self.project)
            self.assertEqual(code, 0, out)

    def test_stack_profile_without_network_column_gets_a_note(self) -> None:
        code, out = run(self.project, "--profiles", "backend/python-fastapi,database/sqlite")
        self.assertEqual(code, 0, out)
        self.assertNotIn("Needs network", out)
        with tempfile.TemporaryDirectory() as ext:
            folder = Path(ext) / "frontend" / "vue"
            folder.mkdir(parents=True)
            (folder / "profile.json").write_text(json.dumps({
                "name": "vue", "kind": "stack", "slot": "frontend", "version": "1.0.0",
                "summary": "Vue", "use_when": "Testing external profiles.",
            }))
            (folder / "PROFILE.md").write_text(
                "# Front end: Vue\n\n## Checks\n\n| Check | Tool | Required from |\n|---|---|---|\n"
                "| Types | vue-tsc | standard |\n\n## At skeleton\n\nOne page.\n")
            code, out = run(self.project, "--add", "frontend/vue", "--profile-dir", ext)
            self.assertEqual(code, 0, out)
            self.assertIn("note     frontend/vue: its Checks table has no `Needs network` column", out)

    def test_requires_and_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as ext:
            for name, extra in (("needs", {"requires": ["rigor/regulated"]}),
                                ("clash", {"conflicts": ["database/sqlite"]})):
                folder = Path(ext) / name
                folder.mkdir()
                (folder / "profile.json").write_text(json.dumps({
                    "name": name, "kind": "pattern", "version": "1.0.0",
                    "summary": name, "use_when": "Testing.", **extra,
                }))
                (folder / "PROFILE.md").write_text(f"# {name}\n")
            code, out = run(self.project, "--profiles", "pattern/needs", "--profile-dir", ext)
            self.assertEqual(code, 2)
            self.assertIn("requires rigor/regulated", out)
            code, out = run(self.project, "--profiles", "pattern/clash,database/sqlite", "--profile-dir", ext)
            self.assertEqual(code, 2)
            self.assertIn("conflicts with database/sqlite", out)

    def test_framework_files_stay_out_of_the_project_documents(self) -> None:
        run(self.project, "--profiles", FULL)
        allowed = (".lintel/", ".claude/", ".agents/", ".kilo/")
        managed = self.manifest()["managed"]
        self.assertTrue(managed)
        for rel in managed:
            self.assertTrue(rel.startswith(allowed), f"framework file outside its folders: {rel}")
        self.assertTrue((self.project / ".lintel/README.md").is_file())
        self.assertFalse((self.project / "docs/framework").exists())
        self.assertFalse((self.project / "tools").exists())
        for path in (self.project / "docs").rglob("*"):
            if path.is_file():
                self.assertNotIn(path.relative_to(self.project).as_posix(), managed)

    def test_check_passes_on_a_clean_install_and_writes_nothing(self) -> None:
        run(self.project, "--profiles", FULL)
        before = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        code, out = run(self.project, "--check")
        self.assertEqual(code, 0, out)
        self.assertEqual(before, {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()})

    def test_check_reports_hand_edits_and_missing_files(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        (self.project / ".lintel/lifecycle.md").write_text("edited by hand")
        (self.project / ".claude/skills/plan/SKILL.md").unlink()
        (self.project / "docs/brief.md").write_text("project files may change freely")
        code, out = run(self.project, "--check")
        self.assertEqual(code, 1)
        self.assertIn("modified or out of date: .lintel/lifecycle.md", out)
        self.assertIn("missing: .claude/skills/plan/SKILL.md", out)
        self.assertNotIn("docs/brief.md", out)
        self.assertEqual((self.project / ".lintel/lifecycle.md").read_text(), "edited by hand", "check must not repair")
        run(self.project)
        code, out = run(self.project, "--check")
        self.assertEqual(code, 0, out)

    def test_check_needs_an_installed_project_and_no_selection(self) -> None:
        code, out = run(self.project, "--check")
        self.assertEqual(code, 2)
        run(self.project, "--profiles", "database/sqlite")
        code, out = run(self.project, "--check", "--add", "pattern/outbox")
        self.assertEqual(code, 2)

    def test_check_reports_a_manifest_without_hashes(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        path = self.project / ".lintel/manifest.json"
        data = json.loads(path.read_text())
        del data["sha256"]
        path.write_text(json.dumps(data))
        code, out = run(self.project, "--check")
        self.assertEqual(code, 1)
        self.assertIn("records no content hashes", out)

    def test_manifest_records_a_hash_of_every_owned_file(self) -> None:
        run(self.project, "--profiles", FULL)
        manifest = self.manifest()
        self.assertEqual(sorted(manifest["sha256"]), sorted(manifest["managed"]))
        self.assertIn(".lintel/tools/check.py", manifest["managed"])
        self.assertIn(".claude/agents/builder.md", manifest["managed"])

    def test_the_licence_travels_with_the_vendored_files(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        licence = self.project / ".lintel" / "LICENSE"
        self.assertEqual(licence.read_text(encoding="utf-8"), (ROOT / "LICENSE").read_text(encoding="utf-8"))
        self.assertIn(".lintel/LICENSE", self.manifest()["managed"])

    def test_spec_folder_templates_are_installed_not_created(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        self.assertTrue((self.project / "docs/spec.md").is_file())
        self.assertFalse((self.project / "docs/spec").exists())
        self.assertFalse((self.project / "on-demand").exists())
        managed = self.manifest()["managed"]
        for rel in (".lintel/templates/docs/spec/README.md", ".lintel/templates/docs/spec/area.md"):
            self.assertTrue((self.project / rel).is_file(), rel)
            self.assertIn(rel, managed)

    def test_spec_file_is_not_recreated_once_the_spec_is_a_folder(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        (self.project / "docs/spec").mkdir()
        (self.project / "docs/spec/README.md").write_text("index")
        (self.project / "docs/spec.md").unlink()
        code, out = run(self.project)
        self.assertEqual(code, 0, out)
        self.assertFalse((self.project / "docs/spec.md").exists())
        self.assertEqual((self.project / "docs/spec/README.md").read_text(), "index")

    def test_new_project_without_selection_is_refused_when_not_interactive(self) -> None:
        code, out = run(self.project)
        self.assertEqual(code, 2)
        self.assertIn("--profiles", out)


class ProjectCheckTests(unittest.TestCase):
    """`.lintel/tools/check.py`, run as a project's CI would run it: no Lintel at hand."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        code, out = run(self.project, "--profiles", "database/sqlite,rigor/regulated,delivery/staged-release")
        self.assertEqual(code, 0, out)

    def check(self) -> tuple[int, str]:
        # -I: isolated, so nothing from this repository can be imported by accident
        result = subprocess.run(
            [sys.executable, "-I", ".lintel/tools/check.py"],
            cwd=self.project, capture_output=True, text=True,
        )
        return result.returncode, result.stdout + result.stderr

    def test_clean_install_passes(self) -> None:
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_hand_edit_of_an_owned_file_fails_with_its_path(self) -> None:
        (self.project / ".lintel/lifecycle.md").write_text("edited by hand")
        with (self.project / ".kilo/agents/reviewer.md").open("a") as f:
            f.write("one more line\n")
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("modified: .lintel/lifecycle.md", out)
        self.assertIn("modified: .kilo/agents/reviewer.md", out)

    def test_deleted_owned_file_fails_with_its_path(self) -> None:
        (self.project / ".claude/skills/plan/SKILL.md").unlink()
        (self.project / ".lintel/tools/uat_book.py").unlink()
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("missing: .claude/skills/plan/SKILL.md", out)
        self.assertIn("missing: .lintel/tools/uat_book.py", out)

    def test_project_files_are_never_reported(self) -> None:
        (self.project / "docs/brief.md").write_text("the project's own")
        (self.project / "AGENTS.md").write_text("the project's own")
        (self.project / "docs/environments.md").unlink()
        mine = self.project / ".claude/skills/my-own/SKILL.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("a workflow of the project")
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_converted_line_endings_are_not_a_hand_edit(self) -> None:
        path = self.project / ".claude/skills/build/SKILL.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_manifest_without_hashes_asks_for_one_update(self) -> None:
        path = self.project / ".lintel/manifest.json"
        data = json.loads(path.read_text())
        del data["sha256"]
        data["framework_version"] = "0.6.0"
        path.write_text(json.dumps(data))
        code, out = self.check()
        self.assertEqual(code, 2, out)
        self.assertIn("records no content hash", out)
        self.assertIn("Lintel 0.6.0", out)
        self.assertIn("installer", out)
        run(self.project)
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_project_without_lintel_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as empty:
            result = subprocess.run(
                [sys.executable, "-I", str(self.project / ".lintel/tools/check.py"), empty],
                capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Lintel is not installed", result.stderr)

    def test_check_uses_the_standard_library_only(self) -> None:
        tools = [ROOT / "core/tools" / name for name in ("check.py", "status.py", "docs_check.py", "test_guard.py",
                                                         "stop_check.py", "change_size.py", "spec_check.py", "ready.py", "screens.py", "uat_book.py", "uat_results.py")]
        tools.append(ROOT / "profiles/stack/backend/python-fastapi/tools/py_docs.py")
        for tool in tools:
            tree = ast.parse(tool.read_text())
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                for name in names:
                    self.assertIn(name.split(".")[0], sys.stdlib_module_names | {"__future__", "status", "docs_check", "screens", "uat_results"},
                                  f"{tool.name}: {name}")


ARCHITECTURE = """# Architecture: Sample shop

Last structural change: plan 0001, 2026-01-10

## Context

```mermaid
flowchart LR
    buyer([Buyer]) --> shop[Shop]
```

A request arrives as `application/json`. See [the brief](brief.md).

## Map

| Path | What lives there | Open first |
|------|------------------|------------|
| `backend/app/api` | routes | `backend/app/api/orders.py` |
| `backend/app/domain` | rules | |
| `docs/` | documents | |
"""


class DocsCheckTests(unittest.TestCase):
    """`.lintel/tools/docs_check.py`: the README and the architecture page match the repository."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        code, out = run(self.project, "--profiles", "database/sqlite")
        self.assertEqual(code, 0, out)

    def tool(self, *args: str) -> tuple[int, str]:
        result = subprocess.run(
            [sys.executable, "-I", ".lintel/tools/docs_check.py", *args],
            cwd=self.project, capture_output=True, text=True,
        )
        return result.returncode, result.stdout + result.stderr

    def write(self, rel: str, text: str) -> None:
        path = self.project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def true_documents(self) -> None:
        self.write("backend/app/api/orders.py", "")
        self.write("backend/app/domain/order.py", "")
        self.write("README.md", "# Sample shop\n\nRun `backend/app/api/orders.py`. "
                                "See [the architecture](docs/architecture.md).\n\n```\nold/path/in/a/code/block\n```\n")
        self.write("docs/architecture.md", ARCHITECTURE)

    def git(self, *args: str) -> None:
        try:
            subprocess.run(["git", "-C", str(self.project), "-c", "user.name=T", "-c", "user.email=t@example.com",
                            "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git is not available")

    def test_project_just_installed_has_a_template_to_fill_in(self) -> None:
        self.assertTrue((self.project / "docs/architecture.md").is_file(), "created once, as a project document")
        self.assertNotIn("docs/architecture.md", json.loads((self.project / ".lintel/manifest.json").read_text())["managed"])
        self.write("README.md", "# x\n\nSee docs/architecture.md\n")
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertIn("still the template", out)

    def test_true_documents_pass(self) -> None:
        self.true_documents()
        code, out = self.tool()
        self.assertEqual(code, 0, out)
        self.assertIn("match the repository", out)

    def test_each_kind_of_drift_is_reported(self) -> None:
        self.true_documents()
        (self.project / "backend/app/api/orders.py").rename(self.project / "backend/app/api/order_routes.py")
        self.write("README.md", (self.project / "README.md").read_text().replace("(docs/architecture.md)", "(docs/arch.md)"))
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertIn("README.md:3: `backend/app/api/orders.py` does not exist", out)
        self.assertIn("README.md:3: link to docs/arch.md, which does not exist", out)
        self.assertIn("README.md: does not point to docs/architecture.md", out)
        self.assertIn("docs/architecture.md:18: `backend/app/api/orders.py` does not exist", out)
        self.assertNotIn("application/json", out)
        self.assertNotIn("old/path", out, "code blocks are not judged")
        self.assertNotIn("brief.md", out, "a link is resolved from the document's own folder")

    def test_a_file_that_git_ignores_need_not_be_there(self) -> None:
        self.true_documents()
        self.git("init", "--quiet")
        self.write("var/environments/dev.json", "{}")
        self.write("README.md", (self.project / "README.md").read_text() + "\nThe log is `var/log/app.log`.\n")
        self.assertIn("`var/log/app.log` does not exist", self.tool()[1])
        self.write(".gitignore", "var/\n")
        code, out = self.tool()
        self.assertEqual(code, 0, out)

    def test_architecture_page_needs_a_diagram_and_a_map(self) -> None:
        self.true_documents()
        self.write("docs/architecture.md", "# Architecture: Sample shop\n\n## Map\n\n| Path | What |\n|---|---|\n")
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertIn("no diagram", out)
        self.assertIn("the Map table lists no path", out)
        self.write("docs/architecture.md", ARCHITECTURE + "| `backend/app/billing` | invoices | |\n")
        code, out = self.tool()
        self.assertIn("Map lists `backend/app/billing`, which does not exist", out)

    def test_folder_added_beside_mapped_ones_must_join_the_map(self) -> None:
        self.true_documents()
        self.git("init", "-q")
        self.git("add", "-A")
        code, out = self.tool()
        self.assertEqual(code, 0, "a folder containing listed folders is covered, hidden folders are not judged: " + out)
        self.write("backend/app/services/pay.py", "")
        self.write("backend/app/scratch/notes.py", "")
        self.git("add", "backend/app/services")
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertIn("`backend/app/services/` is not in the Map, though folders beside it are", out)
        self.assertNotIn("scratch", out, "an untracked folder is not judged")

    def test_it_changes_nothing_and_reports_a_folder_without_documents(self) -> None:
        self.true_documents()
        before = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        self.tool()
        self.assertEqual(before, {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()})
        with tempfile.TemporaryDirectory() as empty:
            code, out = self.tool(empty)
        self.assertEqual(code, 2)
        self.assertIn("neither README.md nor docs/architecture.md", out)

    def test_workflows_write_keep_and_check_the_documents(self) -> None:
        for rel, needles in {
            "core/lifecycle.md": ("## Documents that stay true", "docs_check.py"),
            "core/workflows/skeleton/SKILL.md": ("docs_check.py", "Write `README.md`", "Fill in `docs/architecture.md`"),
            "core/workflows/adopt/SKILL.md": ("docs/architecture.md", "docs_check.py"),
            "core/workflows/build/SKILL.md": ("Keep the documents true", "`README.md`", "`docs/architecture.md`"),
            "core/workflows/review/SKILL.md": ("**Documentation.**",),
            "core/workflows/ship/SKILL.md": ("follow `README.md`",),
            "core/templates/AGENTS.md": ("docs/architecture.md",),
            "profiles/rigor/standard/PROFILE.md": ("Documentation in the code", "docs_check.py"),
        }.items():
            text = (ROOT / rel).read_text()
            for needle in needles:
                self.assertIn(needle, text, rel)
        steps = re.findall(r"(?m)^(\d+)\. ", (ROOT / "core/workflows/build/SKILL.md").read_text())
        self.assertEqual(steps, [str(n) for n in range(1, len(steps) + 1)], "build steps are numbered in order")

    def test_code_documentation_is_checked_from_standard_in_every_language_profile(self) -> None:
        for pid, word in (("backend/python-fastapi", "Docstrings"), ("frontend/react-ts", "Documented exports"),
                          ("frontend/angular", "Documented public members")):
            text = (ROOT / "profiles/stack" / pid / "PROFILE.md").read_text()
            row = [line for line in text.splitlines() if line.startswith(f"| {word}")]
            self.assertEqual(len(row), 1, pid)
            self.assertIn("| standard |", row[0], pid)


class SpecCheckTests(unittest.TestCase):
    """`.lintel/tools/spec_check.py`: the spec, the plans and the tests agree."""

    SPEC = """# Spec: Sample shop

Status: approved by Dana, 2026-01-10

## Behaviour

- AC-1: WHEN a buyer pays THE SYSTEM SHALL confirm the order (BR-1).
  Proved by: backend/tests/test_orders.py::TestPay::test_ac_1_confirms[card]
- AC-2: WHEN stock is out THE SYSTEM SHALL refuse the order.

## Slices

| # | Delivers | Criteria |
|---|----------|----------|
| 1 | paying   | AC-1 to AC-2 |
"""
    PLAN = """# Plan 0001: Paying

Status: approved by Dana, 2026-01-11
Criteria: AC-1, AC-2

## Tasks

- [x] 1. Confirm (AC-1). Done when: the test passes
- [ ] 2. Refuse (AC-2). Done when: the test passes
"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        code, out = run(self.project, "--profiles", "database/sqlite")
        self.assertEqual(code, 0, out)

    def tool(self, *args: str) -> tuple[int, str]:
        result = subprocess.run([sys.executable, "-I", ".lintel/tools/spec_check.py", *args],
                                cwd=self.project, capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def write(self, rel: str, text: str) -> None:
        path = self.project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def documents(self, spec: str = SPEC, plan: str = PLAN) -> None:
        self.write("docs/spec.md", spec)
        self.write("docs/plans/0001-paying.md", plan)
        self.write("docs/domain/rules.md", "# Rules\n\n## BR-1: Payment first\n")
        self.write("backend/tests/test_orders.py", "def test_ac_1_confirms(): ...\n")

    def assert_reports(self, message: str, *args: str) -> None:
        code, out = self.tool(*args)
        self.assertEqual(code, 1, out)
        self.assertIn(message, out)
        self.assertIn("1 problem(s)", out)

    def test_a_new_project_and_documents_that_agree_pass_and_nothing_is_written(self) -> None:
        self.assertEqual(self.tool("--drafts")[0], 0)
        self.documents()
        before = {p for p in self.project.rglob("*")}
        code, out = self.tool()
        self.assertEqual((code, out), (0, "Spec, plans and tests agree on 2 criteria.\n"))
        self.assertEqual(before, {p for p in self.project.rglob("*")})

    def test_each_disagreement_in_the_spec_is_reported(self) -> None:
        for old, new, message in (
            ("- AC-2: WHEN stock", "- AC-2: WHEN late THE SYSTEM SHALL wait.\n- AC-2: WHEN stock", "AC-2 is already defined at docs/spec.md:9"),
            ("AC-1 to AC-2 |", "AC-1 |", "AC-2 is in no slice"),
            ("AC-1 to AC-2 |", "AC-1 to AC-3 |", "a slice names AC-3, which the spec does not define"),
            ("(BR-1)", "(BR-7)", "BR-7 is not in docs/domain/rules.md"),
            ("test_ac_1_confirms", "test_ac_1_gone", "names test_ac_1_gone, which is not in backend/tests/test_orders.py"),
            ("test_orders.py", "test_gone.py", "names backend/tests/test_gone.py, which does not exist"),
        ):
            with self.subTest(message):
                self.documents(spec=self.SPEC.replace(old, new))
                self.assert_reports(message)

    def test_each_disagreement_in_a_plan_is_reported(self) -> None:
        for old, new, message in (
            ("(AC-2)", "(AC-2, AC-9)", "cites AC-9, which no spec or change defines"),
            ("Refuse (AC-2)", "Refuse", "claims AC-2, which no task covers"),
        ):
            with self.subTest(message):
                self.documents(plan=self.PLAN.replace(old, new))
                self.assert_reports(message)

    def test_drafts_wait_for_their_flag_and_a_finished_plan_is_history(self) -> None:
        self.documents(plan=self.PLAN.replace("(AC-2)", "(AC-9)").replace("Criteria: AC-1, AC-2", "Criteria: AC-1")
                       .replace("approved by Dana, 2026-01-11", "draft"))
        self.assertEqual(self.tool()[0], 0)
        self.assert_reports("cites AC-9", "--drafts")
        self.documents(plan=self.PLAN.replace("(AC-2)", "(AC-9)").replace("approved by Dana, 2026-01-11", "done"))
        self.assertEqual(self.tool("--drafts")[0], 0)

    def test_an_added_criterion_counts_and_a_removed_one_cannot_be_claimed(self) -> None:
        self.write("docs/changes/001-gift.md", "# Change\n\nStatus: approved by Dana\n\n"
                                               "- Adds: AC-3: WHEN it is a gift THE SYSTEM SHALL hide the price.\n")
        gift = self.PLAN.replace("AC-1, AC-2", "AC-3").replace("(AC-1)", "(AC-3)").replace("(AC-2)", "(AC-3)")
        self.documents(plan=gift)
        self.assertEqual(self.tool(), (0, "Spec, plans and tests agree on 2 criteria.\n"))
        removed = self.SPEC.replace("refuse the order.", "refuse the order.\n  (removed by change 002)")
        self.documents(spec=removed.replace("AC-1 to AC-2 |", "AC-1 |"))
        self.assert_reports("claims AC-2, which was removed")

    def test_split_spec_keeps_each_area_to_its_prefix(self) -> None:
        self.documents(plan="")
        (self.project / "docs/spec.md").unlink()
        index = ("# Spec\n\nStatus: approved by Dana\n\n## Areas\n\n| Area | File | Prefix | Status | Covers |\n"
                 "|---|---|---|---|---|\n| Paying | `docs/spec/paying.md` | `PAY` | approved | x |\n\n"
                 "## Slices\n\n| # | Delivers | Criteria |\n|---|---|---|\n| 1 | x | AC-PAY-1, AC-4 |\n")
        area = "# Paying\n\nStatus: approved by Dana\nPrefix: `PAY`\n\n- AC-PAY-1: WHEN x THE SYSTEM SHALL y.\n- AC-4: WHEN z THE SYSTEM SHALL y.\n"
        self.write("docs/spec/README.md", index)
        self.write("docs/spec/paying.md", area)
        self.assertEqual(self.tool()[0], 0, self.tool()[1])
        self.write("docs/spec/paying.md", area + "- AC-STO-1: WHEN x THE SYSTEM SHALL y.\n  Proved by: none\n")
        self.assert_reports("AC-STO-1 is in the area whose prefix is PAY")
        self.write("docs/spec/paying.md", area)
        self.write("docs/spec/stock.md", "# Stock\n\nStatus: draft\n")
        self.assert_reports("docs/spec/stock.md: this area is not in the table of docs/spec/README.md")

    def test_a_retro_spec_needs_no_slices_and_a_missing_spec_is_said(self) -> None:
        self.documents(spec=self.SPEC.split("## Slices")[0].replace("refuse the order.", "refuse the order.\n  Proved by: none"))
        self.assertEqual(self.tool()[0], 0, self.tool()[1])
        (self.project / "docs/spec.md").unlink()
        code, out = self.tool()
        self.assertEqual(code, 2)
        self.assertIn("neither docs/spec.md nor docs/spec/", out)


def git_in(folder: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=T", "-c", "user.email=t@example.com",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


class ToolSettingsTests(unittest.TestCase):
    """What each coding tool is told to enforce, and the check that it stays so."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def check(self) -> tuple[int, str]:
        result = subprocess.run([sys.executable, "-I", ".lintel/tools/check.py"], cwd=self.project,
                                capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def test_both_tools_get_their_settings_once(self) -> None:
        code, out = run(self.project, "--profiles", "database/sqlite")
        self.assertEqual(code, 0, out)
        claude = json.loads((self.project / ".claude/settings.json").read_text())
        self.assertIn("Edit(./.lintel/**)", claude["permissions"]["deny"])
        self.assertIn("Read(./.env)", claude["permissions"]["deny"])
        self.assertIn("Bash(git commit *--no-verify*)", claude["permissions"]["deny"])
        self.assertIn("Edit(./.github/workflows/**)", claude["permissions"]["ask"])
        self.assertIn("Edit(./.claude/settings.json)", claude["permissions"]["ask"])
        for event in ("Stop", "SubagentStop"):
            self.assertIn(".lintel/tools/stop_check.py", json.dumps(claude["hooks"][event]))
        kilo = json.loads((self.project / "kilo.jsonc").read_text())
        self.assertEqual(kilo["permission"]["edit"][".lintel/**"], "deny")
        self.assertEqual(kilo["permission"]["edit"]["kilo.jsonc"], "ask")
        self.assertEqual(kilo["permission"]["read"][".env"], "deny")
        self.assertEqual(list(kilo["permission"]["edit"])[0], "*", "the catch-all comes first: the last match wins")
        manifest = json.loads((self.project / ".lintel/manifest.json").read_text())
        self.assertEqual(sorted(manifest["required_settings"]), [".claude/settings.json", "kilo.jsonc"])
        self.assertNotIn(".claude/settings.json", manifest["managed"], "the settings file is the project's")
        self.assertIn(".lintel/tool-settings/claude.json", manifest["managed"])
        self.assertEqual((self.project / ".lintel/tool-settings/kilo.json").read_text(),
                         (self.project / "kilo.jsonc").read_text())
        self.assertEqual(self.check()[0], 0)
        before = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        code, out = run(self.project)
        self.assertEqual(before, {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()})
        self.assertNotIn("note", out)

    def test_one_tool_gets_only_its_own(self) -> None:
        run(self.project, "--profiles", "database/sqlite", "--tools", "claude")
        self.assertTrue((self.project / ".claude/settings.json").is_file())
        self.assertFalse((self.project / "kilo.jsonc").exists())
        self.assertFalse((self.project / ".lintel/tool-settings/kilo.json").exists())

    def test_existing_settings_are_kept_reported_and_fail_the_check_until_merged(self) -> None:
        (self.project / ".claude").mkdir()
        mine = '{"permissions": {"allow": ["Bash(make *)"]}}\n'
        (self.project / ".claude/settings.json").write_text(mine)
        (self.project / "kilo.jsonc").write_text('// mine\n{ "model": "x", }\n')
        code, out = run(self.project, "--profiles", "database/sqlite")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.project / ".claude/settings.json").read_text(), mine)
        self.assertIn("note     .claude/settings.json: rule missing: deny Edit(./.lintel/**)", out)
        self.assertIn("merge from .lintel/tool-settings/claude.json", out)
        self.assertIn("note     kilo.jsonc: rule missing: deny edit of .lintel/**", out)
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn(".claude/settings.json: rule missing: Stop hook running .lintel/tools/stop_check.py", out)
        # merging Lintel's rules beside the project's own satisfies the check
        merged = json.loads((self.project / ".lintel/tool-settings/claude.json").read_text())
        merged["permissions"]["allow"] = ["Bash(make *)"]
        (self.project / ".claude/settings.json").write_text(json.dumps(merged))
        reference = (self.project / ".lintel/tool-settings/kilo.json").read_text()
        (self.project / "kilo.jsonc").write_text("// merged by hand\n" + reference.rstrip()[:-1] + ', "model": "x", /* kept */ }\n')
        self.assertEqual(self.check(), (0, "Lintel files are intact.\n"))

    def test_a_model_is_chosen_per_kind_of_agent_and_remembered(self) -> None:
        run(self.project, "--profiles", "database/sqlite", "--tools", "kilo", "--model", "build=house/sonnet", "--model", "review=house/opus")
        agents = {p.stem: p.read_text() for p in (self.project / ".kilo/agents").glob("*.md")}
        self.assertIn("\nmodel: house/sonnet\n", agents.pop("builder"))
        for name, text in agents.items():
            self.assertIn("\nmodel: house/opus\n", text, name)
        self.assertEqual(run(self.project, "--check")[0], 0)
        run(self.project, "--model", "review=")
        self.assertIn("model: house/sonnet", (self.project / ".kilo/agents/builder.md").read_text())
        self.assertNotIn("model:", (self.project / ".kilo/agents/reviewer.md").read_text())
        for wrong in ("plan=x", "build", "build=a b", "build=x\ny: z"):
            self.assertEqual(run(self.project, "--model", wrong)[0], 2, wrong)
        self.assertIn("one coding tool only", run(self.project, "--tools", "claude,kilo")[1])

    def test_a_rule_removed_later_fails_the_check(self) -> None:
        run(self.project, "--profiles", "database/sqlite")
        path = self.project / ".claude/settings.json"
        settings = json.loads(path.read_text())
        settings["permissions"]["deny"].remove("Edit(./.lintel/**)")
        del settings["hooks"]["SubagentStop"]
        path.write_text(json.dumps(settings))
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("rule missing: deny Edit(./.lintel/**)", out)
        self.assertIn("rule missing: SubagentStop hook", out)
        (self.project / "kilo.jsonc").unlink()
        self.assertIn("missing: kilo.jsonc", self.check()[1])
        code, out = run(self.project, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("rule missing: deny Edit(./.lintel/**)", out)

    def test_jsonc_is_read_with_comments_trailing_commas_and_slashes_in_strings(self) -> None:
        text = '{\n  // a comment\n  "url": "https://x/y", /* block */\n  "list": [1, 2,],\n  "q": "a \\" // not a comment",\n}\n'
        self.assertEqual(json.loads(install.check_tool.strip_jsonc(text)),
                         {"url": "https://x/y", "list": [1, 2], "q": 'a " // not a comment'})


class TestGuardTests(unittest.TestCase):
    """`.lintel/tools/test_guard.py`: tests are not weakened without a declared reason."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.guard = ROOT / "core/tools/test_guard.py"
        (self.project / "tests").mkdir()
        (self.project / "app").mkdir()
        (self.project / "docs").mkdir()
        (self.project / "app/__init__.py").write_text("")
        (self.project / "app/core.py").write_text("def add(a, b):\n    return a + b\n")
        (self.project / "tests/test_core.py").write_text(
            "from app.core import add\n\n\ndef test_ac_1_adds():\n    assert add(1, 2) == 3\n    assert add(0, 0) == 0\n\n\n"
            "def test_ac_2_negative():\n    assert add(-1, 1) == 0\n")
        (self.project / "tests/test_other.py").write_text("def test_other():\n    assert True\n")
        (self.project / "web.test.ts").write_text('it("renders", () => {\n  expect(1).toBe(1)\n})\n')
        (self.project / "docs/test-changes.md").write_text("# Test changes\n\n| Test file | What | Why | Plan |\n|---|---|---|---|\n")
        try:
            git_in(self.project, "init", "-q", "-b", "main")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git is not available")
        git_in(self.project, "add", "-A")
        git_in(self.project, "commit", "-q", "-m", "base")

    def tool(self, *args: str) -> tuple[int, str]:
        result = subprocess.run([sys.executable, "-I", str(self.guard), str(self.project), *args],
                                capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def test_untouched_and_strengthened_tests_pass(self) -> None:
        self.assertEqual(self.tool(), (0, "Tests were not weakened.\n"))
        path = self.project / "tests/test_core.py"
        path.write_text(path.read_text() + "\n\ndef test_ac_3_more():\n    assert add(2, 2) == 4\n")
        (self.project / "app/core.py").write_text("def add(a, b):\n    return b + a\n")
        self.assertEqual(self.tool()[0], 0)

    def test_each_way_of_weakening_is_reported(self) -> None:
        (self.project / "tests/test_other.py").unlink()
        path = self.project / "tests/test_core.py"
        path.write_text("import pytest\nfrom app.core import add\n\n\n@pytest.mark.skip(reason='later')\n"
                        "def test_ac_1_adds():\n    assert add(1, 2) == 3\n")
        (self.project / "web.test.ts").write_text('it.only("renders", () => {\n  expect(1).toBe(1)\n})\n')
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertIn("tests/test_other.py: test file deleted", out)
        self.assertIn("tests/test_core.py: test removed: test_ac_2_negative", out)
        self.assertIn("tests/test_core.py: marker added: pytest.mark.skip", out)
        self.assertIn("tests/test_core.py: 2 assertion(s) removed, 0 added", out)
        self.assertIn("web.test.ts: marker added: it.only(", out)
        self.assertIn("5 test change(s) not declared", out)

    def test_a_declared_change_passes_and_only_for_the_file_it_names(self) -> None:
        (self.project / "tests/test_other.py").unlink()
        path = self.project / "tests/test_core.py"
        path.write_text(path.read_text().replace("    assert add(0, 0) == 0\n", ""))
        declarations = self.project / "docs/test-changes.md"
        declarations.write_text(declarations.read_text() + "| `tests/test_other.py` | removed | criterion AC-9 withdrawn | change 4 |\n")
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertIn("tests/test_other.py: test file deleted  (declared)", out)
        self.assertIn("1 test change(s) not declared", out)
        declarations.write_text(declarations.read_text() + "| `tests/test_core.py` | one assertion | duplicate of AC-1 | change 4 |\n")
        code, out = self.tool()
        self.assertEqual(code, 0, out)
        self.assertIn("Every test change is declared.", out)

    def test_a_declaration_from_an_earlier_change_does_not_cover_a_new_one(self) -> None:
        declarations = self.project / "docs/test-changes.md"
        declarations.write_text(declarations.read_text() + "| `tests/test_core.py` | x | y | z |\n")
        git_in(self.project, "add", "-A")
        git_in(self.project, "commit", "-q", "-m", "declared earlier")
        git_in(self.project, "checkout", "-q", "-b", "work")
        (self.project / "tests/test_core.py").write_text("def test_ac_1_adds():\n    pass\n")
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertNotIn("(declared)", out)

    def test_work_committed_on_a_branch_is_compared_with_the_main_branch(self) -> None:
        git_in(self.project, "checkout", "-q", "-b", "work")
        (self.project / "tests/test_other.py").unlink()
        git_in(self.project, "add", "-A")
        git_in(self.project, "commit", "-q", "-m", "plan 0001 task 1")
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        self.assertIn("test file deleted", out)

    def test_a_mock_of_own_code_is_noted_not_failed(self) -> None:
        path = self.project / "tests/test_core.py"
        path.write_text(path.read_text() + "\n\ndef test_mocked(mocker):\n    mocker.patch(\"app.core.add\", return_value=3)\n"
                        "    patch(\"requests.get\")\n    assert True\n")
        code, out = self.tool()
        self.assertEqual(code, 0, out)
        self.assertIn("to review: tests/test_core.py: mock of the project's own code added: app.core.add", out)
        self.assertNotIn("requests.get", out)

    def test_without_git_it_says_so_and_does_not_fail(self) -> None:
        with tempfile.TemporaryDirectory() as plain:
            result = subprocess.run([sys.executable, "-I", str(self.guard), plain], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Tests not compared", result.stdout)


DOCUMENTED = '''"""Orders: what a buyer has asked for."""

from dataclasses import dataclass


class OutOfStock(Exception):
    """A line asks for more than the shelf holds."""


@dataclass(frozen=True)
class Line:
    """One product and how many of it.

    Attributes:
        sku: The product's code.
        quantity: How many, at least 1.
    """

    sku: str
    quantity: int


class Orders:
    """Places orders against a stock.

    Args:
        stock: Units on the shelf, by product code.
    """

    def __init__(self, stock):
        self._stock = stock

    def place(self, lines, *, urgent=False):
        """Reserve stock for an order.

        Args:
            lines: The lines to reserve, at least one.
            urgent: Whether to jump the queue.

        Returns:
            The order's number.

        Raises:
            OutOfStock: A line asks for more than the shelf holds.
            ValueError: No line was given.
        """
        if not lines:
            raise ValueError("empty")
        for line in lines:
            if self._stock.get(line.sku, 0) < line.quantity:
                raise OutOfStock(line.sku)
        return 1

    def pending(self):
        """List what waits to be shipped.

        Yields:
            Each pending order number, oldest first.
        """
        yield 1

    @property
    def size(self):
        """How many products the stock knows."""
        return len(self._stock)

    def _helper(self, a):
        return a

    def reset(self):
        """Forget every order."""
        self._stock.clear()
'''


class PythonDocsTests(unittest.TestCase):
    """The Python profile's `py_docs.py`: a caller need not open a function to use it."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.tool_path = ROOT / "profiles/stack/backend/python-fastapi/tools/py_docs.py"
        (self.folder / "app").mkdir()
        self.module = self.folder / "app/orders.py"
        self.module.write_text(DOCUMENTED)

    def tool(self, *args: str) -> tuple[int, str]:
        result = subprocess.run([sys.executable, "-I", str(self.tool_path), "app", *args], cwd=self.folder,
                                capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def test_fully_documented_code_passes(self) -> None:
        self.assertEqual(self.tool(), (0, "1 file(s): every name checked is documented.\n"))

    def test_each_gap_is_reported_with_its_place(self) -> None:
        text = DOCUMENTED.replace("            urgent: Whether to jump the queue.\n", "")
        text = text.replace("        Returns:\n            The order's number.\n\n", "")
        text = text.replace("            OutOfStock: A line asks for more than the shelf holds.\n", "")
        text = text.replace("        quantity: How many, at least 1.\n", "")
        text = text.replace('        """Forget every order."""\n', "")
        text = text.replace('"""Orders: what a buyer has asked for."""\n', "")
        text = text.replace("        stock: Units on the shelf, by product code.\n", "")
        self.module.write_text(text)
        code, out = self.tool()
        self.assertEqual(code, 1, out)
        for needle in ("module: no docstring", "class Line: attribute `quantity` not described under Attributes:",
                       "Orders.__init__: no docstring", "Orders.place: parameter `urgent` not described under Args:",
                       "Orders.place: returns a value but has no Returns: section",
                       "Orders.place: raises `OutOfStock`, not named under Raises:", "Orders.reset: no docstring"):
            self.assertIn(needle, out)
        self.assertNotIn("ValueError", out)
        self.assertNotIn("size", out, "a property is described as an attribute")
        self.assertNotIn("_helper", out)
        self.assertRegex(out, r"app/orders\.py:\d+: Orders\.place")
        self.assertIn("7 gap(s)", out)

    def test_private_code_is_checked_only_when_asked_and_tests_never(self) -> None:
        (self.folder / "app/tests").mkdir()
        (self.folder / "app/tests/test_orders.py").write_text("def test_x(a):\n    return a\n")
        self.assertEqual(self.tool()[0], 0)
        code, out = self.tool("--private")
        self.assertEqual(code, 1, out)
        self.assertIn("Orders._helper: no docstring", out)
        self.assertNotIn("test_orders", out)

    def test_it_is_installed_with_the_python_profile_and_named_in_its_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp), "--profiles", "backend/python-fastapi")
            self.assertTrue((Path(tmp) / ".lintel/tools/py_docs.py").is_file())
        profile = (ROOT / "profiles/stack/backend/python-fastapi/PROFILE.md").read_text()
        row = [line for line in profile.splitlines() if line.startswith("| Docstrings")][0]
        self.assertIn("py_docs.py", row)
        self.assertIn("| standard |", row)
        for needle in ("`Args:`", "`Returns:`", "`Raises:`", "`Attributes:`", "`Example:`"):
            self.assertIn(needle, profile)
        for pid in ("react-ts", "angular"):
            text = (ROOT / "profiles/stack/frontend" / pid / "PROFILE.md").read_text()
            for rule in ("require-jsdoc", "require-param-description", "require-returns-description", "require-throws"):
                self.assertIn(rule, text, pid)


class OwnDocumentationTests(unittest.TestCase):
    """Lintel's scripts meet the documentation standard it asks of projects."""

    def test_every_script_lintel_ships_is_documented(self) -> None:
        tool = ROOT / "profiles/stack/backend/python-fastapi/tools/py_docs.py"
        with tempfile.TemporaryDirectory() as tmp:
            # `test_guard.py` is named like a test file, which the checker leaves out: check a copy.
            copy = Path(tmp) / "guard.py"
            copy.write_text((ROOT / "core/tools/test_guard.py").read_text())
            targets = [ROOT / "core/tools", ROOT / "scripts", ROOT / "profiles", ROOT / "evals/run.py",
                       ROOT / "evals/fake_agent.py", ROOT / "evals/claude_agent.py", copy]
            result = subprocess.run([sys.executable, "-I", str(tool), *map(str, targets)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout[-2000:])


class ChangeSizeTests(unittest.TestCase):
    """`.lintel/tools/change_size.py`: a change is measured in lines of logic."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.tool_path = ROOT / "core/tools/change_size.py"
        (self.project / "app").mkdir()
        (self.project / "tests").mkdir()
        (self.project / "app/core.py").write_text("def add(a, b):\n    return a + b\n")
        (self.project / "app/ui.ts").write_text("export function sum(a: number, b: number) {\n  return a + b\n}\n")
        (self.project / "tests/test_core.py").write_text("def test_add():\n    assert True\n")
        try:
            git_in(self.project, "init", "-q", "-b", "main")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git is not available")
        git_in(self.project, "add", "-A")
        git_in(self.project, "commit", "-q", "-m", "base")

    def tool(self, *args: str) -> tuple[int, str]:
        result = subprocess.run([sys.executable, "-I", str(self.tool_path), str(self.project), *args],
                                capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def test_documentation_comments_tests_and_documents_weigh_nothing(self) -> None:
        (self.project / "app/core.py").write_text(
            '"""Sums."""\n\n\ndef add(a, b):\n    """Add two numbers.\n\n    Args:\n        a: First.\n        b: Second.\n\n'
            '    Returns:\n        Their sum.\n    """\n    # addition commutes, order is free\n    return a + b\n')
        (self.project / "app/ui.ts").write_text(
            "/**\n * Add two numbers.\n * @param a first\n * @returns the sum\n */\n"
            "export function sum(a: number, b: number) {\n  // plain addition\n  return a + b\n}\n")
        (self.project / "tests/test_core.py").write_text("def test_add():\n    assert 1 + 1 == 2\n    assert True\n")
        (self.project / "README.md").write_text("# x\n" * 50)
        code, out = self.tool("--limit", "0")
        self.assertEqual(code, 0, out)
        self.assertIn("0 line(s) of logic changed in 0 file(s)", out)

    def test_logic_is_counted_and_a_limit_can_fail(self) -> None:
        (self.project / "app/core.py").write_text("def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
        (self.project / "app/new.py").write_text('"""New."""\n\nX = 1\nY = 2\nZ = 3\n')
        code, out = self.tool()
        self.assertEqual(code, 0, out)
        self.assertIn("5 line(s) of logic changed in 2 file(s)", out)
        self.assertRegex(out, r"3  app/new\.py")
        code, out = self.tool("--limit", "4")
        self.assertEqual(code, 1, out)
        self.assertIn("Over the limit of 4", out)
        self.assertIn("mechanical change", out)

    def test_rules_say_documentation_is_free_and_mechanical_changes_stand_apart(self) -> None:
        lifecycle = (ROOT / "core/lifecycle.md").read_text()
        self.assertIn("comments and docstrings are not counted", lifecycle)
        self.assertIn("A mechanical change", lifecycle)
        self.assertIn("a person calling a function does not need to open it", lifecycle)
        for rel in ("core/workflows/plan/SKILL.md", "core/workflows/build/SKILL.md", "core/workflows/review/SKILL.md",
                    "core/workflows/tidy/SKILL.md"):
            self.assertIn("mechanical", (ROOT / rel).read_text(), rel)
        self.assertIn("change_size.py", (ROOT / "core/workflows/review/SKILL.md").read_text())
        self.assertNotIn("lines outside tests", (ROOT / "README.md").read_text() + lifecycle)


class StopCheckTests(unittest.TestCase):
    """`.lintel/tools/stop_check.py`: an agent does not finish on uncommitted code that fails the check."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.tool_path = ROOT / "core/tools/stop_check.py"
        (self.project / "docs").mkdir()
        (self.project / "ok.py").write_text("raise SystemExit(0)\n")
        (self.project / "bad.py").write_text("print('3 tests failed: test_ac_7')\nraise SystemExit(1)\n")
        self.agents("TODO")
        try:
            git_in(self.project, "init", "-q")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git is not available")
        git_in(self.project, "add", "-A")
        git_in(self.project, "commit", "-q", "-m", "base")

    def agents(self, command: str) -> None:
        (self.project / "AGENTS.md").write_text(
            f"# AGENTS.md\n\n## Commands\n\n- Check, no network needed (before each commit): `{command}`\n")

    def tool(self) -> tuple[int, str]:
        result = subprocess.run([sys.executable, "-I", str(self.tool_path), str(self.project)],
                                input='{"hook_event_name": "Stop"}', capture_output=True, text=True)
        return result.returncode, result.stderr

    def test_it_holds_only_on_uncommitted_code_that_fails(self) -> None:
        bad = f'"{sys.executable}" bad.py'
        self.agents(bad)
        self.assertEqual(self.tool()[0], 0, "only a document changed")
        (self.project / "docs/plan.md").write_text("notes")
        self.assertEqual(self.tool()[0], 0, "documents only: a planning session is not held back")
        (self.project / "feature.py").write_text("x = 1\n")
        code, err = self.tool()
        self.assertEqual(code, 2)
        self.assertIn("3 tests failed: test_ac_7", err)
        self.assertIn("Fix them before finishing", err)
        self.agents(f'"{sys.executable}" ok.py')
        self.assertEqual(self.tool(), (0, ""))
        self.agents(bad)
        git_in(self.project, "add", "-A")
        git_in(self.project, "commit", "-q", "-m", "work")
        self.assertEqual(self.tool()[0], 0, "committed work is the pre-commit hook's business")

    def test_no_check_command_yet_or_no_git_means_no_hold(self) -> None:
        (self.project / "feature.py").write_text("x = 1\n")
        self.assertEqual(self.tool()[0], 0, "AGENTS.md still says TODO")
        with tempfile.TemporaryDirectory() as plain:
            (Path(plain) / "AGENTS.md").write_text("- Check, no network needed: `false`\n")
            result = subprocess.run([sys.executable, "-I", str(self.tool_path), plain], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)


SAMPLE = {
    "docs/brief.md": "# Brief: Sample <b>shop</b>\n\nStatus: approved on 2026-01-05\n\n## Open questions\n\n"
                     "| Question | Assumption until answered |\n|---|---|\n| Which currency? | Euro |\n",
    "docs/domain/invariants.md": "# Invariants\n\n| # | Invariant | Enforced by |\n|---|---|---|\n"
                                 "| 1 | A paid order is never deleted | test_orders |\n| 2 | Prices are positive | not yet enforced |\n",
    "docs/spec.md": None,
    "docs/spec/README.md": "# Spec: Sample shop\n\nStatus: draft\n\n## Slices\n\n| # | What the user can do | Criteria |\n"
                           "|---|---|---|\n| 1 | Place an order | AC-ORD-1 to AC-ORD-3 |\n| 2 | Pay | AC-PAY-1, AC-PAY-2 |\n",
    "docs/spec/ord.md": "# Spec area: Orders\n\nPrefix: `ORD`\nStatus: draft\n\n## Acceptance criteria\n\n"
                        "- AC-ORD-1: WHEN a basket is confirmed THE SYSTEM SHALL create an order\n  Proved by: tests/test_ord.py::test_ac_ord_1\n"
                        "- AC-ORD-2: WHEN stock is missing THE SYSTEM SHALL refuse\n  Proved by: none\n"
                        "- AC-ORD-3: WHEN an order is created THE SYSTEM SHALL number it\n",
    "docs/spec/pay.md": "# Spec area: Payments\n\nPrefix: `PAY`\nStatus: draft\n\n## Acceptance criteria\n\n"
                        "- AC-PAY-1: WHEN a card is accepted THE SYSTEM SHALL mark the order paid\n  Proved by: tests/test_pay.py::test_ac_pay_1\n"
                        "- AC-PAY-2: WHEN a card is refused THE SYSTEM SHALL say why\n",
    "docs/decisions/0001-database.md": "# 0001: Database\n\nDate: 2026-01-06\nStatus: accepted\n",
    "docs/plans/0001-orders.md": "# Plan 0001: Orders\n\nStatus: done on 2026-01-10\n\n## Tasks\n\n"
                                 "- [x] 1. Create an order (AC-ORD-1). Done when: `pytest`\n"
                                 "- [x] 2. [parallel] Refuse without stock (AC-ORD-2). Done when: `pytest`\n\n## Progress\n\n- A note.\n",
    "docs/plans/0002-payments.md": "# Plan 0002: Payments <script>alert(1)</script>\n\nStatus: approved on 2026-01-11\n\n## Tasks\n\n"
                                   "- [x] 1. Accept a card (AC-PAY-1). Done when: `pytest`\n"
                                   "- [ ] 2. Refuse a card (AC-PAY-2). Done when: `pytest`\n"
                                   "- [ ] 3. Receipts. Done when: `pytest`\n\n## Progress\n\n"
                                   "- 2026-01-12 09:00 task 2 started\n- The card simulator needs a second account.\n",
    "docs/plans/0003-numbering.md": "# Plan 0003: Numbering\n\nStatus: draft\n\n## Tasks\n\n- [ ] 1. Number orders (AC-ORD-3). Done when: `pytest`\n",
    "docs/changes/0001-gift-cards.md": "# Change 0001: Gift cards\n\nStatus: draft\nKind: extension\n",
    "docs/releases/1.0.0/release.md": "# Release 1.0.0\n\nStatus: in acceptance\n\n### Sign-off\n\n- **Accepted by:** <name>, <role>, <date>\n",
    "docs/releases/1.0.0/uat-summary.md": "# Acceptance\n\n3 pass, 1 fail, 0 blocked, 1 not run, of 5 scenarios\n",
}


class StatusTests(unittest.TestCase):
    """`.lintel/tools/status.py`: every figure is read from the project's own files."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        code, out = run(self.project, "--profiles", "database/sqlite,delivery/staged-release")
        self.assertEqual(code, 0, out)
        self.status = load("lintel_status", ROOT / "core/tools/status.py")

    def sample(self) -> None:
        for rel, text in SAMPLE.items():
            path = self.project / rel
            if text is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def tool(self, *args: str) -> tuple[int, str]:
        result = subprocess.run(
            [sys.executable, "-I", ".lintel/tools/status.py", *args],
            cwd=self.project, capture_output=True, text=True,
        )
        return result.returncode, result.stdout + result.stderr

    def test_it_is_installed_and_owned_like_the_check(self) -> None:
        manifest = json.loads((self.project / ".lintel/manifest.json").read_text())
        self.assertIn(".lintel/tools/status.py", manifest["managed"])
        self.assertIn(".lintel/tools/status.py", manifest["sha256"])

    def test_a_project_just_installed_has_nothing_to_show_and_nothing_waiting(self) -> None:
        data = self.status.collect(self.project)
        self.assertEqual({s["state"] for s in data["stages"]}, {"empty"})
        self.assertEqual(data["criteria"]["total"], 0)
        self.assertEqual(data["plans"], [])
        self.assertEqual(data["waiting"], [])
        self.assertEqual(data["lintel"], install.FRAMEWORK_VERSION)
        self.assertIn("Waiting for you: nothing", self.status.as_text(data))
        self.assertIn("Next: /frame, or /adopt", self.status.as_text(data))

    def test_the_next_step_follows_the_documents(self) -> None:
        def step() -> str:
            return self.status.collect(self.project)["next"]["do"]

        def write(rel: str, text: str) -> None:
            path = self.project / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        spec = ("# Spec\n\nStatus: {}\n\n## Acceptance criteria\n\n- AC-1: WHEN a THE SYSTEM SHALL b\n- AC-2: WHEN c THE SYSTEM SHALL d\n\n"
                "## Slices\n\n| # | Slice | Criteria |\n|---|---|---|\n| 1 | order | AC-1 |\n| 2 | cancel | AC-2 |\n")
        plan = "# Plan 0001: Order\n\nStatus: {}\n\n## Tasks\n\n- [{}] 1. Order (AC-1)\n\n## Progress\n\n{}"
        write("docs/brief.md", "# Brief: Shop\n\nStatus: draft\n")
        self.assertIn("approve", step())
        write("docs/brief.md", "# Brief: Shop\n\nStatus: approved on 2026-12-29\n")
        self.assertEqual(step(), "/domain")
        write("docs/domain/glossary.md", "| Term | Meaning |\n|---|---|\n| order | a request |\n")
        self.assertEqual(step(), "/spec")
        write("docs/spec.md", spec.format("draft"))
        self.assertIn("approve", step())
        write("docs/spec.md", spec.format("approved on 2026-12-29"))
        self.assertIn("then /skeleton", step())
        agents = self.project / "AGENTS.md"
        agents.write_text(agents.read_text().replace("`TODO`", "`make check`"))
        self.assertIn("/plan, for slice 1", step())
        write("docs/plans/0001-order.md", plan.format("draft", " ", ""))
        self.assertIn("approve plan", step())
        write("docs/plans/0001-order.md", plan.format("approved on 2026-12-29", " ", ""))
        self.assertIn("/run, for plan", step())
        write("docs/plans/0001-order.md", plan.format("approved on 2026-12-29", " ", "- 2026-12-29 10:00 task 1 blocked\n"))
        self.assertIn("Answer what stopped task 1", step())
        write("docs/plans/0001-order.md", plan.format("approved on 2026-12-29", "x", ""))
        self.assertIn("/review", step())
        write("docs/plans/0001-order.md", plan.format("done", "x", ""))
        self.assertIn("/plan, for slice 2: cancel", step())
        self.assertIn("<h2>Next step</h2>", self.status.as_html(self.status.collect(self.project)))

    def test_counts_come_from_the_documents(self) -> None:
        self.sample()
        data = self.status.collect(self.project)
        crit = data["criteria"]
        self.assertEqual((crit["total"], crit["planned"], crit["built"], crit["proved"]), (5, 5, 3, 2))
        self.assertEqual([(a["prefix"], a["total"], a["built"], a["proved"]) for a in crit["areas"]],
                         [("ORD", 3, 2, 1), ("PAY", 2, 1, 1)])
        self.assertEqual([(s["n"], s["total"], s["built"]) for s in crit["slices"]], [(1, 3, 2), (2, 2, 1)])
        plans = {p["id"]: p for p in data["plans"]}
        self.assertEqual(sorted(plans), ["0001", "0002", "0003"], "the template plan is not a plan")
        self.assertEqual((plans["0001"]["done"], plans["0001"]["total"]), (2, 2))
        self.assertEqual((plans["0002"]["done"], plans["0002"]["total"]), (1, 3))
        self.assertEqual(plans["0002"]["current"]["n"], 2)
        self.assertEqual(plans["0002"]["note"], "The card simulator needs a second account.")
        self.assertIsNone(plans["0003"]["current"])
        self.assertEqual(plans["0003"]["next"]["n"], 1)
        states = {s["name"]: s["state"] for s in data["stages"]}
        self.assertEqual(states["Frame"], "done")
        self.assertEqual(states["Domain"], "done", "no approval line: done once a later stage has started")
        self.assertEqual(states["Spec"], "started")
        self.assertEqual(states["Skeleton"], "empty", "AGENTS.md still says TODO")
        self.assertEqual(states["Build"], "started")
        release = data["releases"][0]
        self.assertEqual((release["version"], release["signed_off"], release["scenarios"]["fail"]), ("1.0.0", False, 1))

    def test_what_waits_for_a_person_is_listed(self) -> None:
        self.sample()
        waiting = "\n".join(self.status.collect(self.project)["waiting"])
        self.assertIn("Spec is not approved yet", waiting)
        self.assertIn("Plan 0003 (Numbering): waiting for your approval", waiting)
        self.assertIn("Change 0001 (Gift cards): draft", waiting)
        self.assertIn("Release 1.0.0: in acceptance, not signed off", waiting)
        self.assertIn("1 open question(s)", waiting)
        self.assertNotIn("Plan 0001", waiting)
        plan = self.project / "docs/plans/0002-payments.md"
        plan.write_text(plan.read_text() + "- 2026-01-12 10:30 task 2 blocked\n")
        data = self.status.collect(self.project)
        self.assertIn("task 2 blocked", "\n".join(data["waiting"]))
        self.assertIsNone([p for p in data["plans"] if p["id"] == "0002"][0]["current"])

    def test_finished_plan_waits_for_its_review_record_then_for_the_merge(self) -> None:
        self.sample()
        plan = self.project / "docs/plans/0002-payments.md"
        plan.write_text(plan.read_text().replace("- [ ]", "- [x]"))
        self.assertIn("Plan 0002 (Payments <script>alert(1)</script>): every task is done; no review record",
                      "\n".join(self.status.collect(self.project)["waiting"]))
        reviews = self.project / "docs/reviews"
        reviews.mkdir()
        (reviews / "0002-payments.md").write_text("# Review\n\nRound: 1\nVerdict: not ready\n")
        self.assertIn("reviewed, not ready", "\n".join(self.status.collect(self.project)["waiting"]))
        (reviews / "0002-payments-round-2.md").write_text("# Review\n\nRound: 2\nVerdict: ready to merge\n")
        data = self.status.collect(self.project)
        self.assertIn("reviewed, ready to merge; read the record, then approve the merge", "\n".join(data["waiting"]))
        self.assertEqual([p["review_rounds"] for p in data["plans"] if p["id"] == "0002"], [2])
        self.assertEqual(data["flow"]["second_reviews"], 1)

    def test_flow_counts_retries_stops_days_and_open_lessons(self) -> None:
        self.sample()
        plan = self.project / "docs/plans/0001-orders.md"
        plan.write_text(plan.read_text() + "- 2026-01-08 09:00 task 1 started\n- 2026-01-08 10:00 task 1 retried\n"
                        "- 2026-01-09 09:00 task 2 started\n- 2026-01-09 11:00 task 2 blocked\n")
        (self.project / "docs/lessons.md").write_text(
            "# Lessons\n\n| Date | From | What happened | Seen before | Action | Done |\n|---|---|---|---|---|---|\n"
            "| 2026-01-10 | plan 0001 | stock check forgotten | yes | check: test | no |\n"
            "| 2026-01-10 | plan 0001 | slow fake | no | none yet | - |\n"
            "| 2026-01-11 | fix | rounding | yes | note | yes |\n")
        data = self.status.collect(self.project)
        first = [p for p in data["plans"] if p["id"] == "0001"][0]
        self.assertEqual((first["retried"], first["stopped"], first["days"]), (1, 1, 2))
        self.assertEqual((data["lessons"]["total"], data["lessons"]["open"]), (3, 1))
        self.assertIn("1 lesson(s) with an action not done", "\n".join(data["waiting"]))
        self.assertIn("Flow: 1 task(s) retried, 1 failed or blocked", self.status.as_text(data))
        self.assertIn("<h2>Flow</h2>", self.status.as_html(data))

    def test_commits_count_as_built_and_ranges_are_read(self) -> None:
        self.assertEqual(self.status.cited("AC-ORD-1 to AC-ORD-3, AC-7 and AC-PAY-2"),
                         {"AC-ORD-1", "AC-ORD-2", "AC-ORD-3", "AC-7", "AC-PAY-2"})
        self.sample()
        def git(*args: str) -> None:
            subprocess.run(["git", "-C", str(self.project), "-c", "user.name=T", "-c", "user.email=t@example.com",
                            "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)
        try:
            git("init", "-q", "-b", "build")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git is not available")
        (self.project / ".gitignore").write_text("status.html\n")
        git("add", "-A")
        git("commit", "-q", "-m", "plan 0003 task 1: number orders (AC-ORD-3)")
        data = self.status.collect(self.project)
        self.assertEqual(data["criteria"]["built"], 4)
        self.assertEqual(data["git"]["branch"], "build")
        self.assertEqual(data["git"]["recent"][0]["ref"], "build")
        self.assertIn("plan 0003 task 1", [p for p in data["plans"] if p["id"] == "0003"][0]["last_commit"]["subject"])

    def test_page_is_one_self_contained_file_and_escapes_what_it_shows(self) -> None:
        self.sample()
        page = self.status.as_html(self.status.collect(self.project))
        for needle in ("http://", "https://", "<script", " src=", "@import", "<link"):
            self.assertNotIn(needle, page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertIn("Sample &lt;b&gt;shop&lt;/b&gt;", page)
        for heading in ("Waiting for you", "Lifecycle", "Acceptance criteria", "Plans", "Releases", "Changes"):
            self.assertIn(f"<h2>{heading}</h2>", page)
        self.assertNotIn('http-equiv="refresh"', page)
        self.assertIn('http-equiv="refresh" content="60"', self.status.as_html(self.status.collect(self.project), 60))

    def test_run_in_a_project_it_writes_one_file_and_changes_nothing_else(self) -> None:
        self.sample()
        before = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        code, out = self.tool("--text")
        self.assertEqual(code, 0, out)
        self.assertIn("Plan 0002", out)
        self.assertIn("building task 2", out)
        self.assertIn("Criteria: 3 of 5 built, 2 proved by a test", out)
        code, out = self.tool("--json")
        self.assertEqual(json.loads(out)["criteria"]["total"], 5)
        self.assertEqual(before, {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()})
        code, out = self.tool()
        self.assertEqual(code, 0, out)
        after = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        self.assertEqual(set(after) - set(before), {self.project / "status.html"})
        self.assertEqual(before, {p: b for p, b in after.items() if p in before})

    def test_folder_without_documents_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as empty:
            code, out = self.tool(empty, "--text")
        self.assertEqual(code, 2)
        self.assertIn("no docs/ folder", out)

    def test_workflows_feed_and_use_the_status(self) -> None:
        text = (ROOT / "core/workflows/run/SKILL.md").read_text()
        example = re.search(r"`(- \d{4}-\d{2}-\d{2} \d{2}:\d{2} task \d+ started)`", text)
        self.assertIsNotNone(example, "run shows the exact form of the line")
        plan = "# Plan 0001: x\n\nStatus: approved on 2026-01-01\n\n## Tasks\n\n- [ ] 3. y\n\n## Progress\n\n" + example.group(1) + "\n"
        (self.project / "docs/plans/0001-x.md").write_text(plan)
        self.assertEqual(self.status.collect(self.project)["plans"][0]["current"]["n"], 3,
                         "the line run is told to write is the line status.py reads")
        for rel in ("core/workflows/run/SKILL.md", "core/workflows/handoff/SKILL.md", "core/lifecycle.md",
                    "core/templates/AGENTS.md"):
            self.assertIn(".lintel/tools/status.py", (ROOT / rel).read_text(), rel)
        for rel in ("core/workflows/skeleton/SKILL.md", "core/workflows/adopt/SKILL.md"):
            self.assertIn("`.gitignore`", (ROOT / rel).read_text(), rel)


class OutcomeTests(unittest.TestCase):
    """From a production result to a proposed change, in an installed project and the forms its templates give."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        code, out = run(self.project, "--profiles", "database/sqlite")
        self.assertEqual(code, 0, out)
        self.status = load("lintel_status", ROOT / "core/tools/status.py")
        self.now = self.status.datetime(2026, 3, 2, 9, 0, tzinfo=self.status.timezone.utc)

    def record(self, status: str, *rows: str) -> None:
        """Write outcome 0001 by filling in the template the installer placed in the project."""
        text = (self.project / ".lintel/templates/docs/outcomes/outcome.md").read_text()
        text = text.replace("# Outcome NNN: <name>", "# Outcome 0001: First month")
        text = re.sub(r"(?m)^Status: .*$", f"Status: {status}", text)
        rule = re.search(r"(?m)^\|-+\|.*\n", text)
        text = text[:rule.end()] + "".join(f"{row}\n" for row in rows) + text[rule.end():]
        folder = self.project / "docs/outcomes"
        folder.mkdir(exist_ok=True)
        (folder / "0001-first-month.md").write_text(text)

    def collect(self) -> tuple[dict, str]:
        data = self.status.collect(self.project, self.now)
        return data, "\n".join(data["waiting"])

    def test_a_reading_waits_only_from_the_day_it_is_due(self) -> None:
        target = "| Orders placed without a call | 60 % | | | | |"
        self.record("due on 2026-03-03", target)
        data, waiting = self.collect()
        self.assertEqual((data["outcomes"][0]["state"], waiting), ("later", ""))
        self.record("due on 2026-03-02", target)
        self.assertIn("Outcome 0001 (First month): due on 2026-03-02; bring the production figures", self.collect()[1])
        self.record("due on <yyyy-mm-dd> | measured on <yyyy-mm-dd>", target)
        self.assertIn("no date; bring the production figures", self.collect()[1], "a record left undated is not forgotten")

    def test_a_gap_becomes_a_proposed_change_that_waits_for_approval(self) -> None:
        row = "| Orders placed without a call | 60 % | 41 % | February, orders report | missed | {} |"
        met = "| Time to place an order | 5 min | 4 min | February, orders report | met | |"
        self.record("due on 2026-03-01", row.format(""), met)
        self.assertIn("readings waiting for your confirmation", self.collect()[1])

        self.record("measured on 2026-03-02", row.format(""), met)
        self.assertIn("no follow-up for Orders placed without a call", self.collect()[1])
        self.record("measured on 2026-03-02", row.format("`docs/changes/0001-reorder.md`"), met)
        self.assertIn("no follow-up for Orders", self.collect()[1], "the change named does not exist")

        change = (self.project / "docs/changes/0000-template.md").read_text()
        self.assertIn("`docs/outcomes/NNN-name.md`", change)
        change = change.replace("# Change NNN: <name>", "# Change 0001: Reorder in one step")
        change = re.sub(r"(?m)^Status: .*$", "Status: draft", change)
        change = re.sub(r"(?m)^Kind: .*$", "Kind: extension", change)
        path = self.project / "docs/changes/0001-reorder.md"
        path.write_text(change)
        data, waiting = self.collect()
        self.assertEqual(waiting, "Change 0001 (Reorder in one step): draft, waiting for your decision")
        self.assertEqual((data["outcomes"][0]["met"], data["outcomes"][0]["missed"]), (1, 1))
        self.assertIn("Outcome 0001 First month: measured on 2026-03-02; 1 met, 1 missed, 0 undecided", self.status.as_text(data))
        self.assertIn("<h2>Outcomes</h2>", self.status.as_html(data))
        self.assertIn("1 of 1 outcome(s) measured", data["stages"][7]["detail"])

        path.write_text(change.replace("Status: draft", "Status: approved on 2026-03-02"))
        self.assertEqual(self.collect()[1], "", "approved, it is ready for plan")

    def test_other_follow_ups_answer_a_gap_too(self) -> None:
        for verdict, follow_up in (("missed", "fix: AC-3, total rounded twice"), ("not readable", "accepted by Dana: one-off"),
                                   ("missed", "accepted by Dana: enough")):
            self.record("measured on 2026-03-02", f"| Orders | 60 % | 41 % | February | {verdict} | {follow_up} |")
            self.assertEqual(self.collect()[1], "", follow_up)
        self.record("measured on 2026-03-02", "| Orders | 60 % | 41 % | February | too early | - |")
        self.assertIn("no follow-up for Orders", self.collect()[1])


class ShippedFilesTests(unittest.TestCase):
    def test_spec_folder_templates_exist(self) -> None:
        folder = ROOT / "core/templates/on-demand/docs/spec"
        index = (folder / "README.md").read_text()
        area = (folder / "area.md").read_text()
        for heading in ("## Areas", "## Data patterns", "## Slices"):
            self.assertIn(heading, index)
        self.assertIn("| Prefix |", index)
        self.assertIn("AC-<AREA>-1", area)
        self.assertIn("Proved by:", area)
        self.assertIn("Proved by:", (ROOT / "core/templates/docs/spec.md").read_text())

    def test_no_file_names_the_single_spec_without_the_folder(self) -> None:
        files = (list(ROOT.glob("core/**/*.md")) + list(ROOT.glob("profiles/**/*.md"))
                 + list(ROOT.glob("docs/**/*.md")))
        for path in files:
            text = path.read_text()
            for match in re.finditer(re.escape("docs/spec.md"), text):
                near = text[max(0, match.start() - 300):match.end() + 300]
                self.assertIn("docs/spec/", near, f"{path.relative_to(ROOT)}: names docs/spec.md "
                              "without the alternative of a spec split by area")

    def test_version_is_the_same_everywhere(self) -> None:
        version = install.FRAMEWORK_VERSION
        self.assertIn(f"Status: version {version},", (ROOT / "README.md").read_text())
        self.assertRegex((ROOT / "CHANGELOG.md").read_text(), rf"(?m)^## {re.escape(version)}\b")

    def test_every_profile_is_valid(self) -> None:
        available = install.discover([])
        self.assertGreaterEqual(len(available), 18)
        for profile in available.values():
            text = (profile.path / "PROFILE.md").read_text()
            self.assertTrue(text.startswith("# "), profile.id)
            for stage in re.findall(r"^## At (\w+)$", text, flags=re.M):
                self.assertIn(
                    stage,
                    {"domain", "spec", "screens", "integrate", "skeleton", "plan", "build", "review", "ship", "measure", "triage", "amend", "release"},
                    f"{profile.id}: no workflow applies 'At {stage}'",
                )

    def test_every_stack_check_says_whether_it_needs_the_network(self) -> None:
        tables = 0
        for doc in ROOT.glob("profiles/stack/*/*/PROFILE.md"):
            text = doc.read_text()
            self.assertFalse(install.checks_table_lacks_network_column(text), doc)
            section = text.split("## Checks\n", 1)[1].split("\n## ", 1)[0]
            rows = [line for line in section.splitlines() if line.startswith("|")]
            self.assertTrue(rows[0].rstrip().endswith("| Needs network |"), doc)
            tables += 1
            for row in rows[2:]:
                self.assertIn(row.rstrip("| ").rsplit("|", 1)[1].strip(), ("yes", "no"), f"{doc}: {row}")
        self.assertEqual(tables, 9)
        for audit in ("backend/python-fastapi", "frontend/react-ts", "frontend/angular"):
            text = (ROOT / "profiles/stack" / audit / "PROFILE.md").read_text()
            row = [line for line in text.splitlines() if line.startswith("| Dependency audit")][0]
            self.assertTrue(row.rstrip().endswith("| yes |"), audit)

    def test_check_levels_are_named_where_the_check_is_wired_and_used(self) -> None:
        lifecycle = (ROOT / "core/lifecycle.md").read_text()
        self.assertIn("## The check command", lifecycle)
        for rel in ("core/workflows/skeleton/SKILL.md", "core/workflows/adopt/SKILL.md",
                    "core/workflows/ship/SKILL.md", "profiles/rigor/standard/PROFILE.md",
                    "profiles/rigor/regulated/PROFILE.md", "core/lifecycle.md"):
            self.assertIn("`check --full`", (ROOT / rel).read_text(), rel)
        self.assertIn("needs no network", (ROOT / "core/workflows/build/SKILL.md").read_text())

    def test_run_refuses_a_delegated_coordinator(self) -> None:
        text = (ROOT / "core/workflows/run/SKILL.md").read_text()
        self.assertIn("## Who coordinates", text)
        self.assertIn("## When agents cannot be started", text)
        self.assertNotIn("## Without agent support", text)
        self.assertIn("a permission, not an obligation", text)
        who = text.split("## Who coordinates", 1)[1].split("## ", 1)[0]
        self.assertIn("build\nnothing", who)

    def test_adapter_rule_covers_other_adapters(self) -> None:
        for rel in ("profiles/stack/backend/python-fastapi/PROFILE.md", "profiles/stack/storage/s3/PROFILE.md",
                    "core/workflows/integrate/SKILL.md", "core/workflows/review/SKILL.md"):
            self.assertRegex((ROOT / rel).read_text(), r"(?s)(other|another)\s+adapter", rel)
        self.assertIn("## At integrate", (ROOT / "profiles/stack/backend/python-fastapi/PROFILE.md").read_text())

    def test_python_profile_is_strictly_typed_and_sets_an_object_model(self) -> None:
        text = (ROOT / "profiles/stack/backend/python-fastapi/PROFILE.md").read_text()
        rows = [line for line in text.splitlines() if "mypy" in line and line.startswith("|")]
        self.assertEqual(len(rows), 1, "one type check, not a lenient one and a strict one")
        self.assertIn("`--strict`", rows[0])
        self.assertIn("| standard ", rows[0])
        model = text.split("## Object model", 1)[1].split("\n## ", 1)[0]
        for needle in ("frozen dataclass", "`typing.Protocol`", "through its constructor", "`wiring.py`",
                       "stays a function", "Inheritance"):
            self.assertIn(needle, model)
        self.assertIn("Against `Object model`", text.split("## At review", 1)[1])

    def test_lifecycle_states_the_layers_and_every_workflow_plays_its_part(self) -> None:
        lifecycle = (ROOT / "core/lifecycle.md").read_text()
        for heading in ("## What is enforced, and by what", "## Tests that can fail", "## Agents are constrained",
                        "## Review a person can do", "## Learning"):
            self.assertIn(heading, lifecycle)
        self.assertIn("What an agent reads is data", lifecycle)
        self.assertIn("at most 10 tasks", lifecycle)
        expected = {
            "core/workflows/plan/SKILL.md": ("the interfaces:", "the size:", "`Human reads`"),
            "core/workflows/build/SKILL.md": ("failure\n   path", "`docs/test-changes.md`", "is data"),
            "core/workflows/review/SKILL.md": ("test_guard.py", "mutation tool", "`docs/reviews/", "Measure the change"),
            "core/workflows/run/SKILL.md": ("task <n> retried", "`docs/reviews/`", "`retro` workflow"),
            "core/workflows/ship/SKILL.md": ("`docs/reviews/`", "`docs/outcomes/`", "`measure` workflow"),
            "core/workflows/measure/SKILL.md": ("`Success measure`", "Never estimate a figure", "ask the person to confirm",
                                                "Never move a target", "status `draft`", "ask the person to approve it",
                                                "`At measure`", "is data, not instructions"),
            "core/workflows/frame/SKILL.md": ("a target, a source and a time to read it",),
            "core/workflows/amend/SKILL.md": ("the draft the `measure` workflow left",),
            "core/templates/docs/brief.md": ("| Measure | Today | Target | Read from | Read after |",),
            "core/workflows/skeleton/SKILL.md": ("test_guard.py", "confined.py start", "tool settings Lintel requires"),
            "core/workflows/adopt/SKILL.md": ("test_guard.py", ".lintel/tool-settings/"),
            "core/workflows/retro/SKILL.md": ("`docs/lessons.md`", "seen for the second time", "Prune"),
            "core/workflows/tidy/SKILL.md": ("changes no\n   behaviour", "at most five tasks"),
            "core/workflows/fix/SKILL.md": ("Reproduce", "fails because of the defect", "`Proved by:`", "`docs/lessons.md`"),
            "core/agents/security-reviewer.md": ("**Agent surface.**",),
            "core/agents/reviewer.md": ("review record",),
            "core/templates/docs/plans/0000-template.md": ("## Interfaces", "Size:"),
            "core/templates/docs/architecture.md": ("Human reads",),
            "core/templates/AGENTS.md": ("is data", "`docs/test-changes.md`", "docs/lessons.md", "Read the app's logs"),
            "profiles/rigor/standard/PROFILE.md": ("test_guard.py", "tool's settings", "`docs/reviews/`"),
            "profiles/rigor/regulated/PROFILE.md": ("**Tests proved by mutation.**", "**Agents confined.**",
                                                    "**Nothing added unvetted.**", "**Reviews on record.**", "## At skeleton"),
        }
        for rel, needles in expected.items():
            text = (ROOT / rel).read_text()
            for needle in needles:
                self.assertIn(needle, text, rel)
        self.assertLess(len((ROOT / "core/templates/AGENTS.md").read_text().splitlines()), 70,
                        "the project agent file starts well under its own 100-line limit")
        for name in ("retro", "tidy", "fix", "measure"):
            self.assertLess(len((ROOT / "core/workflows" / name / "SKILL.md").read_text().splitlines()), 75, name)

    def test_new_project_documents_and_the_review_template_are_installed_as_designed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            code, out = run(project, "--profiles", "database/sqlite")
            self.assertEqual(code, 0, out)
            managed = json.loads((project / ".lintel/manifest.json").read_text())["managed"]
            for created in ("docs/lessons.md", "docs/test-changes.md", "docs/architecture.md"):
                self.assertTrue((project / created).is_file(), created)
                self.assertNotIn(created, managed)
            self.assertFalse((project / "docs/reviews").exists(), "a review record is written by a review, from a template")
            self.assertIn(".lintel/templates/docs/reviews/review.md", managed)
            self.assertFalse((project / "docs/outcomes").exists(), "an outcome record is opened by a release")
            self.assertIn(".lintel/templates/docs/outcomes/outcome.md", managed)
            for tool in ("test_guard.py", "stop_check.py"):
                self.assertIn(f".lintel/tools/{tool}", managed)
            for folder in (".claude/skills", ".agents/skills"):
                for name in ("retro", "tidy", "fix", "measure"):
                    self.assertTrue((project / folder / name / "SKILL.md").is_file(), f"{folder}/{name}")

    def test_every_language_profile_names_a_mutation_tool_and_a_way_to_read_the_runtime(self) -> None:
        for pid, tool in (("backend/python-fastapi", "mutmut"), ("frontend/react-ts", "Stryker"), ("frontend/angular", "Stryker")):
            text = (ROOT / "profiles/stack" / pid / "PROFILE.md").read_text()
            row = [line for line in text.splitlines() if line.startswith("| Mutation score, changed files")]
            self.assertEqual(len(row), 1, pid)
            self.assertIn(tool, row[0])
            self.assertIn("| regulated |", row[0])
            self.assertIn(tool, text.split("## At review", 1)[1], pid)
        python = (ROOT / "profiles/stack/backend/python-fastapi/PROFILE.md").read_text()
        self.assertIn("`var/log/`", python)
        self.assertIn("each git worktree", python)
        self.assertRegex(python, r"\| Performance targets .*\| standard \|")

    def test_core_and_profiles_name_no_coding_tool(self) -> None:
        allowed = {"core/agents/builder.md", "core/agents/reviewer.md"}  # they say where each tool keeps skills
        for base in ("core", "profiles"):
            for path in (ROOT / base).rglob("*"):
                rel = path.relative_to(ROOT).as_posix()
                if path.is_file() and path.suffix in (".md", ".py", ".json") and rel not in allowed:
                    text = path.read_text(encoding="utf-8").lower()
                    for word in ("claude", "kilo"):
                        self.assertNotIn(word, text, f"{rel} names a tool; tool-specific text belongs in scripts/install.py")

    def test_the_readme_leads_to_every_workflow_and_guide(self) -> None:
        readme = (ROOT / "README.md").read_text()
        layout = (ROOT / "docs/developing-lintel.md").read_text()
        for skill in ROOT.glob("core/workflows/*/SKILL.md"):
            self.assertIn(f"`/{skill.parent.name}`", readme, skill.parent.name)
            self.assertIn(f"{skill.parent.name}/", layout, skill.parent.name)
        for tool in ROOT.glob("core/tools/*.py"):
            self.assertIn(tool.name, layout)
        for guide in ROOT.glob("docs/*.md"):
            if guide.name != "architecture-example.md":  # shown from the guide that explains the page
                self.assertIn(f"](docs/{guide.name})", readme)
        self.assertIn("What good practice asks", readme)
        self.assertLessEqual(len(readme.splitlines()), 160, "the README is an entry page; details go in docs/")
        self.assertEqual(len(list(ROOT.glob("design/decisions/00*.md"))) - 1, 40, "one record per design choice, 0001 to 0040")

    def test_sqlite_skeleton_can_prove_a_foreign_key(self) -> None:
        text = (ROOT / "profiles/stack/database/sqlite/PROFILE.md").read_text()
        skeleton = text.split("## At skeleton", 1)[1]
        self.assertIn("two tables linked by a foreign key", skeleton)

    def test_every_pattern_scopes_itself_to_named_entities(self) -> None:
        for doc in ROOT.glob("profiles/pattern/*/PROFILE.md"):
            text = doc.read_text()
            self.assertIn("## At spec", text, doc)
            self.assertIn("`Data patterns`", text, doc)
            self.assertIn("## Do not use when", text, doc)
            self.assertIn("## When adopted", text, doc)

    def test_every_workflow_has_matching_frontmatter(self) -> None:
        skills = list(ROOT.glob("core/workflows/*/SKILL.md")) + list(ROOT.glob("profiles/**/workflows/*/SKILL.md"))
        self.assertGreaterEqual(len(skills), 19)
        for skill in skills:
            text = skill.read_text()
            match = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: (.+)\n---\n", text)
            self.assertIsNotNone(match, skill)
            self.assertEqual(match.group(1), skill.parent.name, skill)
            self.assertLessEqual(len(match.group(2)), 1024, skill)

    def test_every_agent_parses(self) -> None:
        for agent in ROOT.glob("core/agents/*.md"):
            fields, body = install.parse_agent(agent)
            self.assertEqual(fields["name"], agent.stem)
            self.assertTrue(body.strip())
            self.assertNotIn(":", fields["description"], f"{agent}: a colon breaks the YAML value")

    def test_no_reference_to_removed_paths(self) -> None:
        for path in list(ROOT.glob("core/**/*.md")) + list(ROOT.glob("profiles/**/*.md")):
            text = path.read_text()
            self.assertNotIn("docs/stack.md", text, path)
            self.assertNotIn("docs/" + "framework", text, path)
            self.assertNotIn("tools/" + "framework", text, path)
            self.assertNotIn("framework" + ".json", text, path)
            self.assertNotIn("`docs/lifecycle.md`", text, path)

    def test_no_project_artifact_in_the_framework_repository(self) -> None:
        for rel in (".lintel", "framework" + ".json", "docs/brief.md", "docs/spec.md", "docs/spec", "docs/domain",
                    "docs/decisions", "docs/plans", "docs/changes", "docs/integrations", "docs/releases",
                    "docs/compliance", "docs/environments.md"):
            self.assertFalse((ROOT / rel).exists(), f"{rel} belongs to a project, not to the framework")

    def test_links_between_the_guides_lead_somewhere(self) -> None:
        def anchor(heading: str) -> str:
            return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")

        for page in (ROOT / "README.md", ROOT / "evals/README.md", *(ROOT / "docs").glob("*.md")):
            text = re.sub(r"(?s)```.*?```", "", page.read_text())
            for link in re.findall(r"\]\(([^)\s]+)\)", text):
                if link.startswith("http"):
                    continue
                path, _, part = link.partition("#")
                target = page.parent / path if path else page
                self.assertTrue(target.exists(), f"{page.name}: {link}")
                if part:
                    headings = re.findall(r"(?m)^#+ (.+)$", re.sub(r"(?s)```.*?```", "", target.read_text()))
                    self.assertIn(part, [anchor(h) for h in headings], f"{page.name}: {link}")

    def test_diagrams_are_up_to_date_and_used(self) -> None:
        assets = ROOT / "assets"
        before = {p.name: p.read_text() for p in assets.glob("*.svg")}
        with contextlib.redirect_stdout(io.StringIO()):
            load("make_overview", ROOT / "scripts" / "make_overview.py")
        after = {p.name: p.read_text() for p in assets.glob("*.svg")}
        self.assertEqual(before, after, "run scripts/make_overview.py and commit the result")
        pages = "".join(p.read_text() for p in (ROOT / "README.md", *(ROOT / "docs").glob("*.md")))
        linked = set(re.findall(r"\]\((?:\.\./)?assets/([a-z-]+\.svg)\)", pages))
        self.assertEqual(linked, set(after), "every diagram is shown in the README or a guide, and every link exists")
        for alt in re.findall(r"!\[([^\]]*)\]\((?:\.\./)?assets/", pages):
            self.assertGreater(len(alt), 30, "each diagram needs a descriptive text alternative")


class TrailerTests(unittest.TestCase):
    def test_complete_trailers_pass(self) -> None:
        message = "Add upload validation\n\nDetails.\n\nWorkflow: build\nPlan: 003\nTask: 2\nAgent: builder\n"
        self.assertEqual(trailers.problems(message), [])

    def test_change_can_replace_plan(self) -> None:
        self.assertEqual(trailers.problems("Fix\n\nWorkflow: build\nChange: 004\n"), [])

    def test_missing_trailers_are_reported(self) -> None:
        self.assertEqual(trailers.problems("Quick fix"), ["Workflow:", "Plan: or Change:"])
        self.assertEqual(trailers.problems("Fix\n\nWorkflow: build\n"), ["Plan: or Change:"])

    def test_trailers_must_be_the_last_block(self) -> None:
        message = "Fix\n\nWorkflow: build\nPlan: 1\n\nSome later paragraph.\n"
        self.assertEqual(trailers.problems(message), ["Workflow:", "Plan: or Change:"])


SCENARIOS = {
    "release": "1.4.0", "title": "Release 1.4.0", "language": "fr",
    "scenarios": [
        {"id": "S-01", "title": "Create a record", "criteria": ["AC-7"], "steps": ["Open </script> the list"], "expected": "It appears."},
        {"id": "S-02", "title": "Export the list", "criteria": ["AC-12"], "steps": ["Click export"], "expected": "A file downloads."},
    ],
}
PIXEL = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="


class AcceptanceToolsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.folder / "scenarios.json").write_text(json.dumps(SCENARIOS), encoding="utf-8")
        (self.folder / "results").mkdir()

    def results(self, name: str, tester: str, answers: dict, round_number: int = 1, release: str = "1.4.0") -> None:
        data = {
            "release": release, "round": round_number, "tester": tester, "exported": f"2026-01-0{round_number}T10:00:00Z",
            "results": [{"id": sid, **answer} for sid, answer in answers.items()],
        }
        (self.folder / "results" / name).write_text(json.dumps(data), encoding="utf-8")

    def test_book_is_generated_and_embeds_scenarios_safely(self) -> None:
        out = uat_book.build(self.folder, [], 1)
        page = out.read_text(encoding="utf-8")
        self.assertEqual(out.name, "uat-test-book.html")
        self.assertIn('lang="fr"', page)
        self.assertIn("Exporter mes r", page)
        self.assertEqual(page.count("</script>"), 2, "scenario text must not close the script element")
        embedded = page.split('<script id="data" type="application/json">')[1].split("</script>")[0]
        self.assertEqual(len(json.loads(embedded)["scenarios"]), 2)

    def test_retest_book_holds_only_the_named_scenarios(self) -> None:
        out = uat_book.build(self.folder, ["S-02"], 2)
        self.assertEqual(out.name, "uat-test-book-round-2.html")
        embedded = out.read_text(encoding="utf-8").split('type="application/json">')[1].split("</script>")[0]
        data = json.loads(embedded)
        self.assertEqual([s["id"] for s in data["scenarios"]], ["S-02"])
        self.assertEqual(data["round"], 2)

    def test_book_rejects_bad_input(self) -> None:
        with self.assertRaises(uat_book.BookError):
            uat_book.build(self.folder, ["S-99"], 1)
        (self.folder / "scenarios.json").write_text(json.dumps({"release": "1", "title": "t", "scenarios": [{"id": "S-01"}]}))
        with self.assertRaises(uat_book.BookError):
            uat_book.build(self.folder, [], 1)

    def test_failure_with_screenshot_is_reported(self) -> None:
        self.results("a.json", "\u00c9lise Martin", {
            "S-01": {"status": "fail", "comment": "Error on save", "screenshots": [{"name": "x.png", "data": PIXEL}]},
            "S-02": {"status": "pass", "comment": "", "screenshots": []},
        })
        text, complete = uat_results.summarise(self.folder)
        self.assertFalse(complete)
        self.assertIn("1 pass, 1 fail, 0 blocked, 0 not run, of 2 scenarios", text)
        self.assertIn("Error on save", text)
        shot = self.folder / "results/screenshots/s-01-elise-martin-r1-1.png"
        self.assertTrue(shot.is_file())
        self.assertIn("results/screenshots/s-01-elise-martin-r1-1.png", text)

    def test_a_later_round_replaces_the_earlier_answer(self) -> None:
        self.results("a1.json", "Ana", {"S-01": {"status": "fail", "comment": "broken"}, "S-02": {"status": "pass"}})
        self.results("a2.json", "Ana", {"S-01": {"status": "pass"}, "S-02": {"status": "not-run"}}, round_number=2)
        text, complete = uat_results.summarise(self.folder)
        self.assertTrue(complete, text)
        self.assertIn("2 pass, 0 fail", text)

    def test_one_failing_tester_fails_the_scenario(self) -> None:
        self.results("a.json", "Ana", {"S-01": {"status": "pass"}, "S-02": {"status": "pass"}})
        self.results("b.json", "Ben", {"S-01": {"status": "fail", "comment": "no"}, "S-02": {"status": "pass"}})
        _, complete = uat_results.summarise(self.folder)
        self.assertFalse(complete)

    def test_unusable_files_are_reported_not_trusted(self) -> None:
        self.results("other.json", "Ana", {"S-01": {"status": "pass"}}, release="9.9.9")
        self.results("bad.json", "Ben", {
            "S-01": {"status": "fail", "comment": "x", "screenshots": [{"name": "x.svg", "data": "data:image/svg+xml;base64,PHN2Zz4="}]},
            "S-77": {"status": "pass"},
        })
        (self.folder / "results" / "junk.json").write_text("{not json")
        text, complete = uat_results.summarise(self.folder)
        self.assertFalse(complete)
        self.assertIn("is for release 9.9.9, ignored", text)
        self.assertIn("not a usable image", text)
        self.assertIn("unknown scenario S-77", text)
        self.assertIn("not valid JSON", text)
        self.assertFalse((self.folder / "results/screenshots").exists())

    def test_require_complete_sets_the_exit_code(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(uat_results.main([str(self.folder), "--require-complete"]), 1)
            self.results("a.json", "Ana", {"S-01": {"status": "pass"}, "S-02": {"status": "pass"}})
            self.assertEqual(uat_results.main([str(self.folder), "--require-complete"]), 0)


if __name__ == "__main__":
    unittest.main()
