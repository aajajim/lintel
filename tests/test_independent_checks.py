"""Tests of what keeps a check independent: confined sessions, hidden scenarios, the risk of a change.

What the real coding tools do with the settings is tried by `real_tools.py`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPROVED = "# Spec\n\nStatus: approved on 2026-12-29\n\n## Acceptance criteria\n\n"
# Stands for a coding tool: says what it was given.
TOOL = """import json, os, sys
settings = json.load(open(sys.argv[2])) if '--settings' in sys.argv else None
print(json.dumps({'args': sys.argv[1:], 'settings': settings, 'env': dict(os.environ), 'cwd': os.getcwd()}))
"""


class ProjectCase(unittest.TestCase):
    """A project with Lintel installed, in git, with an approved spec."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.project, self.scenarios = self.base / "shop", self.base / "shop-scenarios"
        self.project.mkdir()
        subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), str(self.project), "--profiles", "database/sqlite"],
                       check=True, capture_output=True)
        self.write("docs/spec.md", APPROVED + "- AC-1: WHEN a THE SYSTEM SHALL b\n- AC-2: WHEN c THE SYSTEM SHALL d,\n  and e\n"
                                              "- AC-10: WHEN f THE SYSTEM SHALL g\n")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "a")
        self.git("config", "user.email", "a@example.com")
        self.commit()

    def write(self, name: str, text: str, base: Path | None = None) -> None:
        path = (base or self.project) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.project, check=True, capture_output=True, text=True).stdout

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def tool(self, name: str, *args: str, env: dict | None = None, cwd: Path | None = None) -> tuple[int, str]:
        clean = {k: v for k, v in os.environ.items() if k not in ("LINTEL_SCENARIOS", "LINTEL_CONFINED")}
        done = subprocess.run([sys.executable, "-I", str((cwd or self.project) / ".lintel/tools" / name), *args], cwd=cwd or self.project,
                              env=clean | (env or {}), capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr


class ScenarioTests(ProjectCase):
    """`scenarios.py`: which criteria fail, and nothing else."""

    def setUp(self) -> None:
        super().setUp()
        self.write("scenarios.json", json.dumps({"run": [sys.executable, "{file}"]}), self.scenarios)
        self.write("scenarios/AC-1-good.py", "import os, sys; sys.exit(not os.path.isdir(os.environ['SCENARIO_PROJECT'] + '/.lintel'))\n", self.scenarios)
        self.write("scenarios/AC-1-more.py", "print('fine')\n", self.scenarios)
        self.write("scenarios/helper.py", "raise SystemExit(1)\n", self.scenarios)

    def test_a_failure_names_the_criterion_and_nothing_else(self) -> None:
        self.write("scenarios/AC-2-empty-basket.py", "print('expected 3 baskets'); raise SystemExit(1)\n", self.scenarios)
        code, out = self.tool("scenarios.py")
        self.assertEqual(code, 1, out)
        self.assertIn("AC-1: passed\nAC-2: FAILED\n", out)
        self.assertIn("Without a scenario: AC-10\n", out)
        self.assertIn("1 of 2 criteria passed", out)
        self.assertNotRegex(out, "basket|expected")
        code, out = self.tool("scenarios.py", "--detail")
        self.assertIn("AC-2-empty-basket.py: FAILED\n    expected 3 baskets", out)
        self.assertEqual(self.git("status", "--short"), "", "nothing is written in the project")

    def test_all_passing(self) -> None:
        self.assertEqual(self.tool("scenarios.py")[0], 0)

    def test_the_folder_can_be_moved(self) -> None:
        elsewhere = self.base / "other place"
        self.scenarios.rename(elsewhere)
        code, out = self.tool("scenarios.py")
        self.assertEqual(code, 3, out)
        self.assertIn("missing, or cannot be read", out)
        self.assertEqual(self.tool("scenarios.py", env={"LINTEL_SCENARIOS": str(elsewhere)})[0], 0)
        self.assertEqual(self.tool("scenarios.py", "--from", str(elsewhere))[0], 0)

    def test_a_second_working_tree_uses_the_same_scenarios(self) -> None:
        self.git("worktree", "add", "-q", str(self.project / ".worktrees/two"))
        code, out = self.tool("scenarios.py", cwd=self.project / ".worktrees/two")
        self.assertEqual(code, 0, out)

    def test_a_criterion_reworded_or_removed_since(self) -> None:
        self.write("from-the-spec/docs/spec.md", APPROVED + "- AC-1: WHEN a THE SYSTEM SHALL do something older\n", self.scenarios)
        self.write("scenarios/AC-7-gone.py", "raise SystemExit(1)\n", self.scenarios)
        code, out = self.tool("scenarios.py")
        self.assertEqual(code, 0, "a scenario for a criterion no longer in force is not run\n" + out)
        self.assertIn("Reworded since its scenario was written: AC-1\n", out)

    def test_a_scenario_that_cannot_start_fails_and_a_bad_command_is_said(self) -> None:
        self.write("scenarios.json", '{"run": ["no-such-program", "{file}"]}', self.scenarios)
        self.assertEqual(self.tool("scenarios.py")[0], 1)
        for wrong in ('{"run": "python {file}"}', '{"run": ["python"]}', "[]", "{"):
            self.write("scenarios.json", wrong, self.scenarios)
            code, out = self.tool("scenarios.py")
            self.assertEqual(code, 3, wrong)
            self.assertIn("needs \"run\"", out)


class ConfinedTests(ProjectCase):
    """`confined.py`: how a tool is opened, and what the check inside notices."""

    def setUp(self) -> None:
        super().setUp()
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.write("tool.py", TOOL, self.base)
        for name in ("claude", "docker"):
            program = self.bin / name
            program.write_text(f"#!/bin/sh\nexec {sys.executable} {self.base / 'tool.py'} \"$@\"\n")
            program.chmod(0o755)
        self.path = {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}"}

    def test_an_ordinary_session_is_not_confined(self) -> None:
        self.write(".env", "KEY=1\n")
        self.write("scenarios/AC-1.py", "", self.scenarios)
        code, out = self.tool("confined.py", env={"HOME": str(self.base), "HTTPS_PROXY": "http://127.0.0.1:1"})
        self.assertEqual(code, 1, out)
        for said in ("not opened by `confined.py start`", f"write in {self.base}, outside", "write in .lintel/", "read .env", "read the hidden scenarios"):
            self.assertIn(said, out)
        self.assertNotIn("example.com", out, "the proxy refused")
        self.assertEqual([p for p in self.base.rglob(".lintel-probe-*")], [], "probes are removed")

    @unittest.skipIf(os.name == "nt", "the stand-in tool is a shell script")
    def test_the_tool_gets_its_limits_and_no_secret(self) -> None:
        code, out = self.tool("confined.py", "start", "claude", "--allow-host", "github.com", "--pass-env", "MY_TOKEN", "--", "-p", "hello",
                              env=self.path | {"MY_TOKEN": "1", "DB_PASSWORD": "2", "ANTHROPIC_API_KEY": "3"})
        self.assertEqual(code, 0, out)
        self.assertIn("looks like a secret: ", out)
        given = json.loads(next(line for line in out.splitlines() if line.startswith("{")))
        self.assertEqual(given["args"][2:], ["-p", "hello"])
        self.assertEqual((given["env"]["MY_TOKEN"], given["env"]["ANTHROPIC_API_KEY"], given["env"]["LINTEL_CONFINED"]), ("1", "3", "1"))
        self.assertNotIn("DB_PASSWORD", given["env"])
        sandbox = given["settings"]["sandbox"]
        self.assertTrue(sandbox["enabled"] and sandbox["failIfUnavailable"] and sandbox["allowUnsandboxedCommands"] is False)
        self.assertEqual(sandbox["filesystem"]["denyRead"], [str(self.scenarios), f"{self.base}/*-scenarios"])
        self.assertIn("pypi.org", sandbox["network"]["allowedDomains"])
        self.assertEqual(sandbox["network"]["allowedDomains"][-1], "github.com")
        self.assertFalse(Path(given["args"][1]).exists(), "the settings file is removed afterwards")

    def test_a_tool_without_a_sandbox_needs_a_container(self) -> None:
        code, out = self.tool("confined.py", "start", "kilo")
        self.assertEqual(code, 1, out)
        self.assertIn("--container", out)
        code, out = self.tool("confined.py", "start", "vim")
        self.assertIn("does not describe 'vim'", out)

    @unittest.skipIf(os.name == "nt", "the stand-in tool is a shell script")
    def test_the_container_sees_the_project_only(self) -> None:
        self.write(".env", "KEY=1\n")
        code, out = self.tool("confined.py", "start", "kilo", "--container", "image", "--", "run",
                              env=self.path | {"KILO_KEY": "s", "DB_PASSWORD": "2"})
        self.assertEqual(code, 0, out)
        args = json.loads(next(line for line in out.splitlines() if line.startswith("{")))["args"]
        self.assertEqual(args[-3:], ["image", "kilo", "run"])
        self.assertIn("--read-only", args)
        self.assertEqual(args[args.index("--network") + 1], "none")
        mounts = [args[i + 1] for i, a in enumerate(args) if a == "-v"]
        self.assertEqual(mounts, [f"{self.project}:/work/shop", f"{self.project}/.lintel:/work/shop/.lintel:ro", "/dev/null:/work/shop/.env:ro"])
        passed = [args[i + 1] for i, a in enumerate(args) if a == "-e"]
        self.assertEqual(passed, ["HOME=/home/agent", "LINTEL_CONFINED=1", "KILO_KEY"], "names only: values are not on the command line")

    @unittest.skipIf(os.name == "nt", "the stand-in tool is a shell script")
    def test_the_scenario_writer_gets_the_spec_and_not_the_plan(self) -> None:
        self.write("docs/plans/0001-x.md", "secret plan\n")
        self.write("docs/integrations/bank.md", "contract\n")
        code, out = self.tool("confined.py", "start", "claude", "--scenarios", env=self.path)
        self.assertEqual(code, 0, out)
        given = json.loads(next(line for line in out.splitlines() if line.startswith("{")))
        self.assertEqual(given["cwd"], str(self.scenarios))
        self.assertEqual(given["settings"]["sandbox"]["filesystem"]["denyRead"], [str(self.project)])
        seen = {p.relative_to(self.scenarios).as_posix() for p in self.scenarios.rglob("*") if p.is_file() and ".git" not in p.parts}
        self.assertLessEqual({"WRITER.md", "from-the-spec/docs/spec.md", "from-the-spec/docs/integrations/bank.md"}, seen)
        self.assertFalse([p for p in seen if "plan" in p or "architecture" in p or "decisions" in p])
        self.assertTrue((self.scenarios / "WRITER.md").read_text().startswith("You write scenarios"))

    def test_scenarios_wait_for_an_approved_spec_and_stay_outside(self) -> None:
        self.write("docs/spec.md", APPROVED.replace("approved on 2026-12-29", "draft"))
        self.assertIn("docs/spec.md is not approved", self.tool("confined.py", "start", "claude", "--scenarios")[1])
        self.write("docs/spec.md", APPROVED)
        code, out = self.tool("confined.py", "start", "claude", "--scenarios", env={"LINTEL_SCENARIOS": str(self.project / "hidden")})
        self.assertEqual(code, 1)
        self.assertIn("inside the project", out)


class RiskTests(ProjectCase):
    """`risk.py`: a level, and every reason for it."""

    def level(self, **files: str) -> str:
        for name, text in files.items():
            self.write(name.replace("__", "/").replace("_DOT_", "."), text)
        code, out = self.tool("risk.py")
        self.assertEqual(code, 0, out)
        return out

    def test_low(self) -> None:
        self.assertEqual(self.level(src__list_DOT_py="x = 1\n", docs__lessons_DOT_md="y\n").splitlines()[0], "Risk: low")

    def test_what_makes_a_change_high(self) -> None:
        for path, reason in (("src/auth/login.py", "sign-in"), ("src/InvoiceService.ts", "money"), ("db/migrations/0004_x.sql", "migration"),
                             ("Dockerfile", "deployment"), (".github/workflows/ci.yml", "CI pipeline"), ("AGENTS.md", "agents"),
                             (".claude/settings.json", "agents"), ("kilo.jsonc", "agents"), (".agents/skills/new/SKILL.md", "agents")):
            with self.subTest(path):
                self.write(path, "x = 1\n")
                out = self.tool("risk.py")[1]
                self.assertTrue(out.startswith("Risk: high\n"), out)
                self.assertIn(reason, out)
                self.git("checkout", "-q", ".")
                self.git("clean", "-fdq")

    def test_words_that_only_look_alike_do_not_count(self) -> None:
        self.assertTrue(self.level(src__author_DOT_py="x = 1\n", src__coffee_DOT_py="x = 1\n", src__syntax_DOT_py="x = 1\n").startswith("Risk: low"))

    def test_a_path_people_read_and_a_weakened_test(self) -> None:
        self.write("docs/architecture.md", "# A\n\n## Map\n\n| Path | What | Open first | Human reads |\n|---|---|---|---|\n| `src/core` | x | y | yes |\n| `src/ui` | x | y | no |\n")
        self.write("tests/test_a.py", "def test_a():\n    assert 1\n")
        self.commit()
        self.assertTrue(self.level(src__ui__a_DOT_py="x = 1\n").startswith("Risk: low"))
        self.assertIn("`Human reads`: src/core/a.py", self.level(src__core__a_DOT_py="x = 1\n"))
        (self.project / "tests/test_a.py").unlink()
        self.assertIn("weakens a test: tests/test_a.py", self.tool("risk.py")[1])

    def test_medium(self) -> None:
        self.assertIn("medium: touches a dependency: requirements.txt", self.level(requirements_DOT_txt="x==1\n"))
        self.commit()
        self.git("switch", "-qc", "work")
        out = self.level(src__big_DOT_py="".join(f"x{i} = {i}\n" for i in range(201)))
        self.assertTrue(out.startswith("Risk: medium\n"), out)
        self.assertIn("201 lines of logic", out)


if __name__ == "__main__":
    unittest.main()
