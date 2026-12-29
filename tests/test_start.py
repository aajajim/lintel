"""Tests of the guided setup and of the check of a machine."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import start  # noqa: E402

ENTERPRISE = {"Front end": "frontend/angular", "Main database": "database/postgresql", "Services": "storage/s3",
              "Code host": "Bitbucket Data Center", "CI": "Jenkins", "Hosting": "OpenShift", "Coding tool": "Kilo Code",
              "Delivery": "delivery/staged-release", "Model for building": "house/sonnet"}


def written(answers: dict[str, str]) -> str:
    return start.HEAD + "".join(f"| {k} | {v} |\n" for k, v in answers.items())


class StartCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.project = self.base / "orders"

    def run_it(self, *argv: str, typed: list[str] | None = None) -> tuple[int, str]:
        """Run the script; `typed` holds what a person types, or None when nobody is there."""
        out = io.StringIO()
        keys = mock.patch("builtins.input", side_effect=[*typed, EOFError()] if typed is not None else EOFError())
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), keys:
            code = start.main([str(self.project), *argv])
        return code, out.getvalue()

    def company(self, answers: dict[str, str]) -> str:
        folder = self.base / "company"
        folder.mkdir()
        (folder / "setup.md").write_text(written(answers))
        return str(folder)

    def manifest(self) -> dict:
        return json.loads((self.project / ".lintel/manifest.json").read_text())

    def profiles(self) -> set[str]:
        return {p["id"] for p in self.manifest()["profiles"]}


class SetupTests(StartCase):
    def test_answers_are_asked_written_down_and_installed(self) -> None:
        typed = ["2", "", "1", "9", "2", "1,3", "Hive | read-only", "1", "1", "1", "", "", "2", "", "", "2", "house/sonnet", ""]
        code, out = self.run_it(typed=typed)
        self.assertEqual(code, 0, out)
        self.assertIn("not one of the choices", out)  # 9, for the main database
        answers = start.table(self.project / start.SETUP)
        self.assertEqual(answers["Front end"], "frontend/react-ts")
        self.assertEqual(answers["Services"], "auth/oidc, storage/s3")
        self.assertEqual(answers["Other systems"], "Hive / read-only")
        self.assertEqual(answers["Model for building"], "house/sonnet")
        self.assertIn("frontend/react-ts", self.profiles())
        self.assertIn("Next, open the project in your coding tool: /frame", out)

    def test_a_company_decides_and_only_the_rest_is_asked(self) -> None:
        folder = self.company(ENTERPRISE)
        extra = Path(folder) / "profiles/hosting/openshift"
        extra.mkdir(parents=True)
        (extra / "profile.json").write_text(json.dumps({"name": "openshift", "kind": "stack", "slot": "hosting", "version": "1.0.0",
                                                        "summary": "s", "use_when": "u", "needs": [{"command": "oc"}]}))
        (extra / "PROFILE.md").write_text("# Hosting: OpenShift\n")
        text = written(ENTERPRISE | {"Services": "storage/s3, hosting/openshift"})
        (Path(folder) / "setup.md").write_text(text)
        code, out = self.run_it("--company", folder, typed=["", "", "", "", "", "", "", ""])
        self.assertEqual(code, 0, out)
        for label in ENTERPRISE:
            self.assertNotIn(f"\n{label}. ", out)
        self.assertIn("\nDesign system. ", out)
        self.assertIn("hosting/openshift", self.profiles())
        self.assertIn({"command": "oc", "for": "hosting/openshift"}, self.manifest()["needs"])
        self.assertIn("model: house/sonnet", (self.project / ".kilo/agents/builder.md").read_text())
        self.assertFalse((self.project / ".claude").exists())
        self.assertFalse((self.project / ".github").exists(), "the starter for GitHub does not suit these answers")
        self.assertTrue((self.project / ".git").is_dir())
        self.assertEqual(len(json.loads((self.project / ".vscode/tasks.json").read_text())["tasks"]), 3)
        # The company's profiles are found again without naming the folder.
        self.assertEqual(self.run_it()[0], 0)
        self.assertIn("hosting/openshift", self.profiles())

    def test_an_edited_answer_is_applied_and_nothing_else_is_touched(self) -> None:
        self.assertEqual(self.run_it("--company", self.company(ENTERPRISE), "--yes")[0], 0)
        start.install.main([str(self.project), "--add", "pattern/outbox"])
        path = self.project / start.SETUP
        text = path.read_text().replace("database/postgresql", "database/oracle") + "\nA note of ours.\n"
        path.write_text(text)
        (self.project / "docs/brief.md").write_text("# Brief: mine\n")
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("nothing is asked", out)
        self.assertLessEqual({"database/oracle", "pattern/outbox"}, self.profiles())
        self.assertNotIn("database/postgresql", self.profiles())
        self.assertEqual(path.read_text(), text)
        self.assertEqual((self.project / "docs/brief.md").read_text(), "# Brief: mine\n")

    def test_the_starter_is_used_when_it_suits(self) -> None:
        answers = {"Back end": "backend/python-fastapi", "Main database": "database/postgresql", "Hosting": "One Linux machine",
                   "Front end": "frontend/angular"}
        code, out = self.run_it("--company", self.company(answers), "--yes")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.project / "backend/app/main.py").is_file())
        self.assertIn("frontend/angular", self.profiles())
        for tool in ("check.py", "docs_check.py", "spec_check.py"):
            done = subprocess.run([sys.executable, f".lintel/tools/{tool}"], cwd=self.project, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, tool + done.stdout + done.stderr)

    def test_a_company_gets_its_starter_with_its_own_files(self) -> None:
        answers = {"Front end": "frontend/angular", "Back end": "backend/python-fastapi", "Main database": "database/postgresql",
                   "Code host": "Bitbucket Data Center", "CI": "Jenkins", "Hosting": "OpenShift"}
        folder = self.company(answers)
        mine = Path(folder) / "files/deploy/company.json"
        mine.parent.mkdir(parents=True)
        mine.write_text('{"registry": "registry.example.com/team"}\n')
        code, out = self.run_it("--company", folder, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("angular-fastapi-openshift", out)
        self.assertTrue((self.project / "Jenkinsfile").is_file())
        self.assertFalse((self.project / ".github").exists())
        self.assertEqual((self.project / "deploy/company.json").read_text(), mine.read_text())
        # Later runs apply answers; they never put the company's files back.
        (self.project / "deploy/company.json").write_text("{}\n")
        self.assertEqual(self.run_it("--company", folder)[0], 0)
        self.assertEqual((self.project / "deploy/company.json").read_text(), "{}\n")

    def test_the_starter_comes_with_its_code_for_the_services_chosen(self) -> None:
        answers = {"Front end": "frontend/angular", "Back end": "backend/python-fastapi", "Main database": "database/postgresql",
                   "Code host": "Bitbucket Data Center", "CI": "Jenkins", "Hosting": "OpenShift", "Services": "storage/s3"}
        code, out = self.run_it("--company", self.company(answers), "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("working code for storage/s3", out)
        self.assertIn("storage/s3", self.profiles())
        self.assertTrue((self.project / "backend/app/adapters/storage/s3.py").is_file())

    def test_an_older_project_proposes_what_it_has(self) -> None:
        self.project.mkdir()
        start.install.main([str(self.project), "--profiles", "database/oracle,storage/s3,rigor/regulated", "--tools", "claude"])
        before = self.profiles()
        code, out = self.run_it("--yes")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.profiles(), before)
        self.assertEqual(self.manifest()["tools"], ["claude"])

    def test_what_cannot_be_done_is_said_and_leaves_nothing(self) -> None:
        self.assertIn("nobody answered", self.run_it()[1])
        self.assertFalse(self.project.exists())
        folder = self.company({"Main database": "database/hive"})
        self.assertIn("'database/hive' is not a choice for Main database", self.run_it("--company", folder)[1])
        (Path(folder) / "setup.md").write_text(written({"Databse": "x"}))
        code, out = self.run_it("--company", folder, "--yes")
        self.assertEqual(code, 2)
        self.assertIn("unknown choice(s): Databse", out)
        self.assertFalse(self.project.exists())


class Mirror(BaseHTTPRequestHandler):
    def do_HEAD(self) -> None:
        self.send_response(401)
        self.end_headers()

    def log_message(self, *_: object) -> None:
        pass


@unittest.skipIf(os.name == "nt", "the stand-in commands are shell scripts")
class ReadyTests(StartCase):
    """`.lintel/tools/ready.py`, with commands that stand for the real ones."""

    def setUp(self) -> None:
        super().setUp()
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.command("git", "case \"$*\" in *user.email*) exit 1;; *user.name*) echo A;; *ls-remote*) echo 'fatal: denied' >&2; exit 128;; "
                            "*get-url*) echo x;; esac")
        server = HTTPServer(("127.0.0.1", 0), Mirror)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f"http://127.0.0.1:{server.server_port}/npm"
        (self.project / "docs").mkdir(parents=True)
        (self.project / ".lintel").mkdir()

    def command(self, name: str, script: str) -> None:
        path = self.bin / name
        path.write_text(f"#!/bin/sh\n{script}\n")
        path.chmod(0o755)

    def look(self, needs: list[dict], answers: dict[str, str]) -> tuple[int, str]:
        (self.project / ".lintel/manifest.json").write_text(json.dumps({"needs": needs}))
        (self.project / start.SETUP).write_text(written(answers))
        done = subprocess.run([sys.executable, "-I", str(ROOT / "core/tools/ready.py"), str(self.project)], capture_output=True, text=True,
                              env={"PATH": str(self.bin), "NO_PROXY": "127.0.0.1"})
        self.assertEqual(done.stderr, "")
        return done.returncode, done.stdout

    def test_what_is_missing_is_named_with_what_to_do(self) -> None:
        self.command("podman", "echo 'cannot connect to the machine' >&2; exit 125")
        self.command("npm", "echo https://registry.npmjs.org/")
        code, out = self.look([{"command": "node", "for": "frontend/angular"},
                               {"command": "npm", "for": "frontend/angular", "mirror": ["config", "get", "registry"]}],
                              {"Containers on this machine": "podman", "Package mirror": self.address, "Hosting": "OpenShift"})
        self.assertEqual(code, 1, out)
        for line in ("MISSING  git user.email", "MISSING  the repository origin: git cannot read it: fatal: denied", "MISSING  node",
                     "MISSING  podman: it is installed but does not run: cannot connect", "it answers (with 401",
                     "MISSING  npm using the mirror: it takes packages from registry.npmjs.org", "look     your access to OpenShift"):
            self.assertIn(line, out)

    def test_a_ready_machine_passes(self) -> None:
        self.command("git", "echo A")
        self.command("npm", f"echo {self.address}")
        self.command("docker", "exit 0")
        self.command("code", "echo some.Tool")
        code, out = self.look([{"command": "npm", "for": "x", "mirror": ["config", "get", "registry"]},
                               {"command": "tool", "extension": "some.tool", "for": "the coding tool"}],
                              {"Containers on this machine": "docker", "Package mirror": self.address})
        self.assertEqual(code, 0, out)
        self.assertIn("some.tool in the editor", out)
        self.assertNotIn("MISSING", out)


if __name__ == "__main__":
    unittest.main()
