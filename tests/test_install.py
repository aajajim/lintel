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

UAT = ROOT / "profiles/delivery/staged-release/tools"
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
        self.assertFalse((self.project / ".lintel/tools/uat_book.py").exists())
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
        self.assertFalse(tool.exists())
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
        tree = ast.parse((ROOT / "core/tools/check.py").read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            for name in names:
                self.assertIn(name.split(".")[0], sys.stdlib_module_names | {"__future__"}, name)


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
                    {"domain", "spec", "integrate", "skeleton", "plan", "build", "review", "ship", "amend", "release"},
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

    def test_diagrams_are_up_to_date_and_used(self) -> None:
        assets = ROOT / "assets"
        before = {p.name: p.read_text() for p in assets.glob("*.svg")}
        with contextlib.redirect_stdout(io.StringIO()):
            load("make_overview", ROOT / "scripts" / "make_overview.py")
        after = {p.name: p.read_text() for p in assets.glob("*.svg")}
        self.assertEqual(before, after, "run scripts/make_overview.py and commit the result")
        readme = (ROOT / "README.md").read_text()
        linked = set(re.findall(r"\]\(assets/([a-z-]+\.svg)\)", readme))
        self.assertEqual(linked, set(after), "every diagram is shown in the README, and every link exists")
        for alt in re.findall(r"!\[([^\]]*)\]\(assets/", readme):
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
