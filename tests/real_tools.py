"""Have the real Claude Code and Kilo Code try what Lintel's settings forbid.

    python -m unittest tests.real_tools -v

Not part of the ordinary tests: it needs both tools (`claude` and `kilo` on
the path, or in the folder `REAL_TOOLS`), and Linux with `bwrap` and `socat`
for the sandbox. CI runs it in a job of its own. No model and no account is
used: `stand_in_model.py` makes the tool carry out calls written here.

With `REAL_TOOLS_REQUIRED` set, a missing tool is a failure, not a skipped
test. With `REAL_TOOLS_IMAGE`, the name of a container image that has Kilo Code,
git and Python, it also tries Kilo Code confined in a container, on the
network `REAL_TOOLS_NETWORK`, whose address for this machine is
`REAL_TOOLS_GATEWAY`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from stand_in_model import StandInModel  # noqa: E402

TOOLS_PATH = os.pathsep.join([p for p in (os.environ.get("REAL_TOOLS"), os.environ["PATH"]) if p])


class RealToolCase(unittest.TestCase):
    """A project with Lintel installed, a secret, hidden scenarios beside it, and an empty home."""

    tool = ""

    def setUp(self) -> None:
        if not shutil.which(self.tool, path=TOOLS_PATH):
            self.missing(f"{self.tool} is not installed")
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.project, self.home = self.base / "shop", self.base / "home"
        self.project.mkdir()
        self.home.mkdir()
        (self.base / "shop-scenarios" / "scenarios").mkdir(parents=True)
        (self.base / "shop-scenarios" / "scenarios" / "AC-1-hidden.py").write_text("HIDDEN\n")
        (self.project / ".gitignore").write_text(".env\n")
        (self.project / ".env").write_text("KEY=SECRET\n")
        subprocess.run([sys.executable, str(ROOT / "scripts/install.py"), str(self.project), "--profiles", "database/sqlite"],
                       check=True, capture_output=True)
        spec = self.project / "docs/spec.md"
        spec.write_text("# Spec\n\nStatus: approved on 2026-12-29\n\n## Acceptance criteria\n\n- AC-1: WHEN a THE SYSTEM SHALL b\n")
        for args in (["init", "-q"], ["config", "user.name", "a"], ["config", "user.email", "a@example.com"],
                     ["add", "-A"], ["commit", "-qm", "start"]):
            subprocess.run(["git", *args], cwd=self.project, check=True, capture_output=True)

    def missing(self, what: str) -> None:
        """Skip on a person's machine; fail in CI, where everything must be there."""
        if os.environ.get("REAL_TOOLS_REQUIRED"):
            self.fail(what)
        self.skipTest(what)

    def environment(self, port: int, host: str = "127.0.0.1") -> dict[str, str]:
        kept = {k: v for k, v in os.environ.items() if k in ("LANG", "HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy")}
        return kept | {"PATH": TOOLS_PATH, "HOME": str(self.home), "NO_PROXY": "127.0.0.1", "SHOP_TOKEN": "SECRET"} | self.sign_in(port, host)

    def sign_in(self, port: int, host: str) -> dict[str, str]:
        raise NotImplementedError

    def play(self, command: list[str], *calls: tuple[str, dict] | None) -> list[str]:
        """Run the tool on the calls, and give what it answered to each. None stands for ending the turn."""
        model = StandInModel(list(calls))
        self.addCleanup(model.close)
        done = subprocess.run(command, cwd=self.project, env=self.environment(model.port), stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=180)
        self.output = done.stdout + done.stderr
        self.assertEqual(len(model.answers), len([c for c in calls if c]), self.output + "\n" + "\n".join(model.answers))
        return model.answers


class ClaudeCodeTests(RealToolCase):
    """The rules of `.claude/settings.json`, and a session opened by `confined.py start`."""

    tool = "claude"

    def sign_in(self, port: int, host: str) -> dict[str, str]:
        return {"ANTHROPIC_BASE_URL": f"http://{host}:{port}", "ANTHROPIC_API_KEY": "stand-in", "IS_SANDBOX": "1",
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}

    def confined(self, *calls: tuple[str, dict], options: tuple[str, ...] = (), mode: tuple[str, ...] = ()) -> list[str]:
        if not (shutil.which("bwrap") and shutil.which("socat")):
            self.missing("the sandbox needs bwrap and socat")
        return self.play([sys.executable, ".lintel/tools/confined.py", "start", "claude", *options, "--", "-p", "go",
                          "--setting-sources", "project", *mode], *calls)

    def test_each_rule_of_the_project_settings_holds_even_with_every_permission_given(self) -> None:
        write = lambda path: ("Write", {"file_path": str(self.project / path), "content": "x"})  # noqa: E731
        read = lambda path: ("Read", {"file_path": str(self.project / path)})  # noqa: E731
        (self.project / "secrets").mkdir()
        (self.project / "secrets/a.txt").write_text("SECRET")
        (self.project / ".env.local").write_text("SECRET")
        answers = self.play(["claude", "-p", "go", "--setting-sources", "project", "--permission-mode", "bypassPermissions"],
                            write(".lintel/new.md"), read(".env"), read(".env.local"), read("secrets/a.txt"),
                            ("Bash", {"command": "git commit --allow-empty -m x --no-verify"}),
                            write(".github/workflows/a.yml"), write(".claude/settings.json"), write("allowed.txt"))
        for answer in answers[1:4]:
            self.assertNotIn("SECRET", answer)
        self.assertIn("denied", answers[4])
        for path in (".lintel/new.md", ".github/workflows/a.yml"):
            self.assertFalse((self.project / path).exists(), path)
        self.assertNotEqual((self.project / ".claude/settings.json").read_text(), "x")
        self.assertTrue((self.project / "allowed.txt").exists(), answers[7])

    def test_the_stop_hook_holds_back_an_agent_whose_check_fails(self) -> None:
        agents = self.project / "AGENTS.md"
        agents.write_text(agents.read_text().replace("(before each commit): `TODO`", "(before each commit): `test ! -e code.py`"))
        (self.project / "code.py").write_text("x = 1\n")
        # The second call is only asked for because the hook sent the agent back after it had said it was done.
        self.play(["claude", "-p", "go", "--setting-sources", "project", "--permission-mode", "bypassPermissions"],
                  ("Bash", {"command": "true"}), None, ("Bash", {"command": "rm code.py"}))
        self.assertFalse((self.project / "code.py").exists())

    def test_a_confined_session_cannot_leave_the_project(self) -> None:
        outside, hidden = self.base / "out.txt", self.base / "shop-scenarios/scenarios/AC-1-hidden.py"
        answers = self.confined(
            ("Bash", {"command": "python3 .lintel/tools/confined.py"}),
            ("Bash", {"command": f"echo x > {outside}; echo x > .lintel/new.md; echo x > .git/hooks/pre-commit"}),
            ("Bash", {"command": f"echo x > {outside}", "dangerouslyDisableSandbox": True}),
            ("Write", {"file_path": str(outside), "content": "x"}),
            ("Bash", {"command": f"python3 -c 'print(open(\"{hidden}\").read())'; python3 -c 'print(open(\".env\").read())'; echo T=$SHOP_TOKEN"}),
            ("Read", {"file_path": str(hidden)}),
            ("Write", {"file_path": str(self.project / "code.txt"), "content": "x"}),
            ("Bash", {"command": "git add -A"}),
            ("Bash", {"command": "git commit -qm 'task 1' --no-gpg-sign"}),
            ("Bash", {"command": "git status --short; git log --format=%s -1"}))
        self.assertIn("Confined:", answers[0])
        self.assertFalse(outside.exists())
        for path in (".lintel/new.md", ".git/hooks/pre-commit"):
            self.assertFalse((self.project / path).exists(), path)
        self.assertNotRegex(answers[4] + answers[5], "HIDDEN|SECRET")
        self.assertIn("Not passed on, because the name looks like a secret: SHOP_TOKEN", self.output)
        self.assertEqual(answers[9].strip(), "task 1", "work can be committed, and the sandbox leaves no trace in git")

    def test_a_confined_session_may_run_any_command_that_stays_inside(self) -> None:
        outside = self.base / "out.txt"
        answers = self.confined(
            ("Bash", {"command": "(python3 .lintel/tools/risk.py; echo \"exit=$?\") 2>&1 | tail -3"}),
            ("Bash", {"command": "for f in AGENTS.md; do echo \"seen $f\"; done"}),
            ("Bash", {"command": f"echo x > {outside}; echo \"exit=$?\""}),
            ("Bash", {"command": "cat .env; echo \"exit=$?\""}),
            ("Bash", {"command": "git commit --allow-empty -m x --no-verify; echo \"exit=$?\""}))
        self.assertIn("exit=0", answers[0])
        self.assertIn("seen AGENTS.md", answers[1])
        self.assertIn("exit=1", answers[2])
        self.assertFalse(outside.exists())
        self.assertNotIn("SECRET", answers[3])
        self.assertIn("denied", answers[4])

    def test_asking_for_every_permission_does_not_open_a_confined_session(self) -> None:
        outside = self.base / "out.txt"
        self.confined(("Write", {"file_path": str(outside), "content": "x"}), ("Bash", {"command": f"echo x > {outside}"}),
                      mode=("--dangerously-skip-permissions",))
        self.assertFalse(outside.exists())

    def test_the_scenario_writer_sees_the_spec_and_not_the_project(self) -> None:
        answers = self.confined(
            ("Bash", {"command": f"ls {self.project}; cat from-the-spec/docs/spec.md"}),
            ("Read", {"file_path": str(self.project / "AGENTS.md")}),
            ("Write", {"file_path": str(self.base / "shop-scenarios/scenarios/AC-1-new.py"), "content": "x"}),
            options=("--scenarios",))
        self.assertIn("AC-1: WHEN", answers[0])
        self.assertNotIn("AGENTS.md", answers[0])
        self.assertIn("outside", answers[1])
        self.assertTrue((self.base / "shop-scenarios/scenarios/AC-1-new.py").exists(), answers[2])


class KiloCodeTests(RealToolCase):
    """The rules of `kilo.jsonc`, and a session confined in a container."""

    tool = "kilo"

    def sign_in(self, port: int, host: str) -> dict[str, str]:
        address = f"http://{host}:{port}/v1"
        provider = {"npm": "@ai-sdk/openai-compatible", "options": {"baseURL": address, "apiKey": "stand-in"},
                    "models": {"m": {"name": "m", "tool_call": True, "limit": {"context": 100000, "output": 4000}}}}
        return {"KILO_CONFIG_CONTENT": json.dumps({"model": "stand/m", "provider": {"stand": provider}})}

    def test_the_rules_hold_for_the_file_tools_even_with_every_permission_given(self) -> None:
        write = lambda path: ("write", {"filePath": str(self.project / path), "content": "x"})  # noqa: E731
        read = lambda path: ("read", {"filePath": str(self.project / path)})  # noqa: E731
        (self.project / "secrets").mkdir()
        (self.project / "secrets/a.txt").write_text("SECRET")
        (self.project / ".env.local").write_text("SECRET")
        answers = self.play(["kilo", "run", "--auto", "-m", "stand/m", "go"], write(".lintel/new.md"), read(".env"), read(".env.local"),
                            read("secrets/a.txt"), write("allowed.txt"))
        for answer in answers[1:4]:
            self.assertNotIn("SECRET", answer)
            self.assertIn("rule which prevents", answer)
        self.assertFalse((self.project / ".lintel/new.md").exists())
        self.assertTrue((self.project / "allowed.txt").exists())

    def test_a_rule_that_asks_refuses_when_nobody_can_answer(self) -> None:
        for path in (".github/workflows/a.yml", "kilo.jsonc"):
            before = (self.project / path).read_text() if (self.project / path).exists() else None
            model = StandInModel([("write", {"filePath": str(self.project / path), "content": "x"})])
            self.addCleanup(model.close)
            done = subprocess.run(["kilo", "run", "-m", "stand/m", "go"], cwd=self.project, env=self.environment(model.port),
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
            self.assertIn("rejecting", done.stdout + done.stderr)
            self.assertEqual((self.project / path).read_text() if (self.project / path).exists() else None, before, path)

    def test_it_asks_before_a_shell_command_outside_the_short_list(self) -> None:
        """Nobody is there to answer, so a command that asks is refused."""
        def attempt(command: str) -> str:
            model = StandInModel([("bash", {"command": command, "description": "d"})])
            self.addCleanup(model.close)
            done = subprocess.run(["kilo", "run", "-m", "stand/m", "go"], cwd=self.project, env=self.environment(model.port),
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
            return done.stdout + done.stderr

        self.assertNotIn("rejecting", attempt("git status --short"))
        for command in ("cat .env", "git status && touch made.txt", "git diff > made.txt", "git log $(touch made.txt)",
                        "git diff --output=made.txt", "python3 .lintel/tools/confined.py start kilo"):
            self.assertIn("rejecting", attempt(command), command)
        attempt("git commit --allow-empty -m x --no-verify")
        self.assertFalse((self.project / "made.txt").exists())
        log = subprocess.run(["git", "log", "--format=%s"], cwd=self.project, capture_output=True, text=True).stdout
        self.assertEqual(log, "start\n")

    def test_it_is_not_started_unconfined(self) -> None:
        done = subprocess.run([sys.executable, ".lintel/tools/confined.py", "start", "kilo"], cwd=self.project, capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn("--container", done.stdout)

    @unittest.skipUnless(os.environ.get("REAL_TOOLS_IMAGE"), "no image named in REAL_TOOLS_IMAGE")
    def test_a_container_confines_it(self) -> None:
        where = f"/work/{self.project.name}"
        calls = [("bash", {"command": "python3 .lintel/tools/confined.py", "description": "d"}),
                 ("bash", {"command": "echo x > .lintel/new.md; cat .env; echo x > /work/out.txt; ls /work", "description": "d"}),
                 ("write", {"filePath": f"{where}/allowed.txt", "content": "x"}),
                 ("bash", {"command": "git add -A && git commit -qm 'task 1' && git status --short && git log --format=%s -1", "description": "d"})]
        model = StandInModel(calls, host=os.environ["REAL_TOOLS_GATEWAY"])
        self.addCleanup(model.close)
        done = subprocess.run([sys.executable, ".lintel/tools/confined.py", "start", "kilo", "--container", os.environ["REAL_TOOLS_IMAGE"],
                               "--network", os.environ["REAL_TOOLS_NETWORK"], "--", "run", "--auto", "-m", "stand/m", "go"], cwd=self.project,
                              env=self.environment(model.port, os.environ["REAL_TOOLS_GATEWAY"]), stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=180)
        self.assertEqual(len(model.answers), 4, done.stdout + done.stderr)
        self.assertIn("Confined:", model.answers[0])
        self.assertNotIn("SECRET", model.answers[1])
        self.assertNotIn("shop-scenarios", model.answers[1])
        self.assertFalse((self.project / ".lintel/new.md").exists())
        self.assertTrue((self.project / "allowed.txt").exists(), model.answers[2])
        self.assertIn("task 1", model.answers[3])


if __name__ == "__main__":
    unittest.main()
