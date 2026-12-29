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
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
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
                        'python3 tools/build_record.py describe image.tar.gz "$GITHUB_SHA"',
                        'python3 tools/rehearse.py image.tar.gz "$GITHUB_SHA"', "docker build --build-arg"):
            for flow in (own, (STARTER / "project/.github/workflows/ci.yml").read_text()):
                self.assertIn(command, flow)


class FakeIssues(HTTPServer):
    """As much of GitHub's issues as alert_issues.py uses, on this machine."""

    def __init__(self) -> None:
        self.issues: list[dict] = []
        self.comments: list[tuple[int, str]] = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_: object) -> None:
                pass

            def answer(self, data: object) -> None:
                text = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(text)))
                self.end_headers()
                self.wfile.write(text)

            def body(self) -> dict:
                return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

            def do_GET(self) -> None:
                first = self.path.endswith("&page=1")
                self.answer([i for i in server.issues if i["state"] == "open"] if first else [])

            def do_POST(self) -> None:
                parts, body = self.path.split("/issues")[1].strip("/").split("/"), self.body()
                if parts == [""]:
                    server.issues.append({"number": len(server.issues) + 1, "state": "open", "title": body["title"],
                                          "body": body["body"], "labels": [{"name": n} for n in body["labels"]]})
                    self.answer(server.issues[-1])
                elif parts[1] == "comments":
                    server.comments.append((int(parts[0]), body["body"]))
                    self.answer({})
                else:
                    server.issues[int(parts[0]) - 1]["labels"] += [{"name": n} for n in body["labels"]]
                    self.answer([])

            def do_DELETE(self) -> None:
                number, _, label = self.path.split("/issues/")[1].split("/")
                issue = server.issues[int(number) - 1]
                issue["labels"] = [each for each in issue["labels"] if each["name"] != label]
                self.answer([])

        super().__init__(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.serve_forever, daemon=True).start()


class AlertIssuesTests(unittest.TestCase):
    """An alert opens one issue, whatever it does afterwards."""

    DOWN = {"name": "ServiceDown", "target": "ST-1", "since": "2026-12-29T10:00:00Z", "value": "0", "summary": "It is down."}

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "alerts.json"
        self.github = FakeIssues()
        self.addCleanup(self.github.server_close)
        self.addCleanup(self.github.shutdown)

    def report(self, *alerts: dict, environment: str = "staging") -> None:
        self.file.write_text(json.dumps({"version": "v1", "alerts": list(alerts)}))
        address = f"http://127.0.0.1:{self.github.server_address[1]}"
        done = subprocess.run([sys.executable, "-I", str(STARTER / "project/tools/alert_issues.py"), environment, str(self.file)],
                              env={"GITHUB_API_URL": address, "GITHUB_REPOSITORY": "a/b", "GITHUB_TOKEN": "t", "NO_PROXY": "*"},
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_an_alert_opens_one_issue_and_a_repeat_opens_none(self) -> None:
        for _ in range(3):
            self.report(self.DOWN)
        self.assertEqual([i["title"] for i in self.github.issues], ["Alert on staging: ServiceDown"])
        self.assertIn("ST-1", self.github.issues[0]["body"])
        self.assertEqual(self.github.comments, [])

    def test_stopping_and_coming_back_are_noted_once_each_in_the_same_issue(self) -> None:
        for alerts in ([self.DOWN], [], [], [self.DOWN], [self.DOWN]):
            self.report(*alerts)
        self.assertEqual(len(self.github.issues), 1)
        self.assertEqual([c[1].split(",")[0].split(".")[0] for c in self.github.comments], ["The alert has stopped", "Raised again"])

    def test_an_alert_after_its_issue_was_closed_opens_another(self) -> None:
        self.report(self.DOWN)
        self.github.issues[0]["state"] = "closed"
        self.report(self.DOWN)
        self.assertEqual(len(self.github.issues), 2)

    def test_when_nothing_watches_no_alert_is_said_to_have_stopped(self) -> None:
        self.report(self.DOWN)
        self.report({**self.DOWN, "name": "NoAnswer"})
        self.assertEqual((len(self.github.issues), self.github.comments), (2, []))

    def test_two_environments_do_not_share_an_issue(self) -> None:
        self.report(self.DOWN)
        self.report(self.DOWN, environment="production")
        self.assertEqual(len(self.github.issues), 2)


if __name__ == "__main__":
    unittest.main()
