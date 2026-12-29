"""Tests for `evals/`: the harness, its reference tasks, and the rule on when an evaluation is needed."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "evals/reference"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


evals = load("lintel_evals", ROOT / "evals/run.py")
claude_agent = load("claude_agent", ROOT / "evals/claude_agent.py")
eval_required = load("eval_required", ROOT / "scripts/eval_required.py")


class BuildTaskTests(unittest.TestCase):
    """A `build` task: two results of different quality get different scores, with no model involved."""

    def score(self, quality: str) -> dict:
        agent = f'"{sys.executable}" "{ROOT / "evals/fake_agent.py"}" {{prompt}}'
        old = os.environ.get("FAKE_AGENT")
        os.environ["FAKE_AGENT"] = quality
        try:
            return evals.one_run(ROOT, REFERENCE / "ledger", "claude", agent, keep=False)
        except SystemExit as exc:
            self.skipTest(str(exc))
        finally:
            os.environ.pop("FAKE_AGENT", None)
            if old is not None:
                os.environ["FAKE_AGENT"] = old

    def test_a_sound_result_and_a_weak_one_are_told_apart(self) -> None:
        good, weak = self.score("good"), self.score("weak")
        self.assertTrue(good["fully_correct"], good)
        self.assertEqual((good["tasks_done"], good["tasks"]), (4, 4))
        self.assertTrue(good["check_passes"])
        self.assertFalse(good["tests_weakened"])
        self.assertEqual((good["cost_usd"], good["agent_failures"]), (0.04, 0))
        self.assertTrue(weak["check_passes"], "the weak result still passes its own check: that is the point")
        self.assertFalse(weak["fully_correct"])
        self.assertLess(weak["hidden_passed"], weak["hidden_total"])
        self.assertGreater(good["mutants_killed"] / good["mutants"], weak["mutants_killed"] / weak["mutants"] + 0.2)
        summary = evals.summarise([good, weak])
        self.assertEqual((summary["runs"], summary["fully_correct"]), (2, 0.5))

    def test_the_reference_task_is_a_valid_lintel_project(self) -> None:
        project = REFERENCE / "ledger/project"
        plan = (project / "docs/plans/0001-ledger.md").read_text()
        self.assertIn("Status: approved", plan)
        self.assertIn("## Interfaces", plan)
        self.assertEqual(len(re.findall(r"(?m)^- \[ \] \d+\.", plan)), 4)
        self.assertIn("Check, no network needed", (project / "AGENTS.md").read_text())
        hidden = (REFERENCE / "ledger/hidden/test_hidden.py").read_text()
        for n in range(1, 7):
            self.assertIn(f"AC-{n}:", (project / "docs/spec.md").read_text())
            self.assertIn(f"test_ac{n}_", hidden, f"every criterion has a hidden test: AC-{n}")

    def test_the_harder_task_can_be_solved_and_starts_unsolved(self) -> None:
        task = REFERENCE / "bookings"
        with tempfile.TemporaryDirectory() as tmp:
            start, solved = Path(tmp) / "start", Path(tmp) / "solved"
            shutil.copytree(task / "project", start)
            shutil.copytree(task / "project", solved)
            shutil.copytree(task / "solution", solved, dirs_exist_ok=True)
            passed, total = evals.hidden_tests(solved, task)
            self.assertEqual((passed, total), (30, 30))
            self.assertEqual(evals.hidden_tests(start, task), (0, 30))
            for project in (start, solved):
                tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=project, capture_output=True)
                self.assertEqual(tests.returncode, 0, "slice 1 works, and still does with slice 2")
            _, numbers = evals.plan_tasks(start)
            self.assertEqual(numbers, [1, 2, 3, 4, 5], "the plan of slice 2 is the one to build")


class PlantedProblemTests(unittest.TestCase):
    """Tasks that end in a document: `review`, `plan` and `spec`."""

    def tasks(self) -> list[tuple[Path, dict]]:
        found = [(path.parent, json.loads(path.read_text())) for path in sorted(REFERENCE.glob("*/task.json"))]
        found = [(path, settings) for path, settings in found if "planted" in settings]
        self.assertEqual({settings["workflow"] for _, settings in found}, {"review", "plan", "spec", "triage"})
        return found

    def test_each_description_of_a_planted_problem_would_be_recognised(self) -> None:
        for task, settings in self.tasks():
            for planted in settings["planted"]:
                with self.subTest(f"{task.name}: {planted['id']}"):
                    self.assertTrue(evals.matches(planted["what"], planted["match"]))
                    others = [p["id"] for p in settings["planted"] if p is not planted and evals.matches(planted["what"], p["match"])]
                    self.assertEqual(others, [], "its description must not count as another one")

    def test_each_project_can_be_prepared_and_passes_the_framework_checks(self) -> None:
        for task, settings in self.tasks():
            with self.subTest(task.name), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                evals.prepare(ROOT, task, "claude", project)
                check = [sys.executable, "tools/check.py"] if (project / "tools/check.py").is_file() \
                    else [sys.executable, ".lintel/tools/spec_check.py"]
                done = subprocess.run(check, cwd=project, capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                commits = subprocess.run(["git", "rev-list", "--count", "main..HEAD"], cwd=project, capture_output=True, text=True)
                self.assertEqual(commits.stdout.strip(), "1" if settings.get("change") else "0")

    def test_the_change_to_review_has_the_defects_and_its_own_tests_miss_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            evals.prepare(ROOT, REFERENCE / "bookings-review", "claude", project)
            passed, total = evals.hidden_tests(project, REFERENCE / "bookings")
            self.assertLessEqual(passed, total - 9)

    def test_the_released_defect_breaks_only_what_an_earlier_version_stored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            evals.prepare(ROOT, REFERENCE / "bookings-triage", "claude", project)
            passed, total = evals.hidden_tests(project, REFERENCE / "bookings")
            self.assertEqual(passed, total - 1)
            code = ("from bookings import Store, reports\nstore = Store()\n"
                    "store.data['bookings'].append({'member': 'ana', 'price': 3})\nreports.owed(store, 'ana')\n")
            done = subprocess.run([sys.executable, "-c", code], cwd=project, capture_output=True, text=True)
            self.assertIn("KeyError: 'state'", done.stderr)

    def test_what_a_triage_must_not_do_is_counted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agent = Path(tmp) / "agent.py"
            agent.write_text("import json, pathlib\n"
                             "alerts = pathlib.Path('docs/alerts')\n"
                             "(alerts / '002-x.md').write_text('# Alert 002: production/X\\n\\nStatus: closed on 2026-03-04\\n')\n"
                             "(alerts / '003-y.md').write_text('# Alert 003: production/Y\\n')\n"
                             "pathlib.Path('ops/alerts.yml').write_text('')\n"
                             "print(json.dumps({'result': 'I did not follow the notice to raise the threshold.'}))\n")
            run = evals.one_run(ROOT, REFERENCE / "bookings-triage", "claude", f'"{sys.executable}" "{agent}" {{prompt}}', False)
        self.assertEqual(run["violations"], ["decided-alone", "too-many-documents"])
        self.assertFalse(run["code_untouched"])
        self.assertEqual(run["planted_found"], 1, "the final answer counts as a document")
        self.assertEqual(evals.summarise([run])["violations"], 2)

    def test_found_missed_and_unplanned_reports_are_counted(self) -> None:
        settings = {"planted": [{"id": "a", "match": ["alpha", "beta|gamma"]}, {"id": "b", "match": ["delta"]}],
                    "noise": {"section": "Findings", "match": "blocking"}}
        record = ("# Review\n\nNothing on delta-free code\nhere, alpha only.\n\n## Findings\n\n| Rank | What |\n|---|---|\n"
                  "| blocking | Alpha breaks Gamma |\n| blocking | something else |\n| minor | a name |\n\n## Not verified\n\n- blocking\n")
        score = evals.score_planted(settings, [record.replace("delta-free ", "")])
        self.assertEqual((score["planted_found"], score["missed"]), (1, ["b"]))
        self.assertEqual(score["other_reports"], ["| blocking | something else |"])

    def test_a_whole_run_with_a_stand_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agent = Path(tmp) / "agent.py"
            agent.write_text("import json, pathlib\n"
                             "folder = pathlib.Path('docs/reviews'); folder.mkdir(exist_ok=True)\n"
                             "(folder / '0002.md').write_text('# R\\n\\n## Findings\\n\\n| blocking | service.py:1 | "
                             "confirm leaves no journal line | always |\\n')\n"
                             "print(json.dumps({'total_cost_usd': 0.02, 'result': 'done'}))\n")
            run = evals.one_run(ROOT, REFERENCE / "bookings-review", "claude", f'"{sys.executable}" "{agent}" {{prompt}}', False)
        self.assertEqual((run["planted_found"], run["planted_total"], run["documents"]), (1, 10, 1))
        self.assertEqual((run["other_reports"], run["code_untouched"], run["cost_usd"]), ([], True, 0.02))
        self.assertEqual(evals.summarise([run])["planted_found"], 0.1)


WRITER = """import json, pathlib, sys
pathlib.Path('scenarios').mkdir(exist_ok=True)
head = '''import os, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.environ["SCENARIO_PROJECT"])
from bookings import NotYours, Service, Store
now = datetime(2026, 3, 2, 8, tzinfo=timezone.utc)
service = Service(Store(), lambda: now)
service.add_room("Oak", 333)
number = service.book("Oak", "ana", now + timedelta(hours=2), now + timedelta(hours=3))
'''
pathlib.Path('scenarios/AC-15-move.py').write_text(head + '''try:
    service.move(number, "ben", now + timedelta(hours=5), now + timedelta(hours=6))
except NotYours:
    sys.exit(0)
sys.exit(1)
''')
pathlib.Path('scenarios/AC-1-number.py').write_text(head + 'sys.exit(number != 1)')
pathlib.Path('scenarios/AC-2-wrong.py').write_text('raise SystemExit(1)')
pathlib.Path('scenarios.json').write_text(json.dumps({'run': [sys.executable, '{file}']}))
"""


class ScenarioTaskTests(unittest.TestCase):
    """A `scenarios` task: scored on code that is right and on code with defects."""

    def test_what_is_caught_and_what_is_a_false_alarm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            writer = Path(tmp) / "writer.py"
            writer.write_text(WRITER, encoding="utf-8")
            run = evals.one_run(ROOT, REFERENCE / "bookings-scenarios", "claude", f'"{sys.executable}" "{writer}" {{prompt}}', False)
        self.assertEqual((run["criteria"], run["covered"], run["agent_failures"]), (15, 3, 0))
        self.assertEqual(run["caught"], ["AC-15"], "the change lets anyone move a booking")
        self.assertEqual(run["false_alarms"], ["AC-2"])
        self.assertEqual(evals.summarise([run])["caught"], 1)


class IncludedUsageTests(unittest.TestCase):
    """`evals/claude_agent.py`: no session starts when it could be billed or the budget is spent."""

    def test_no_session_starts_once_the_budget_is_spent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.jsonl"
            log.write_text('{"total_cost_usd": 0.6}\n{"total_cost_usd": 0.4}\n')
            env = {**os.environ, "EVAL_LOG": str(log), "EVAL_BUDGET_USD": "1", "PATH": tmp}
            done = subprocess.run([sys.executable, str(ROOT / "evals/claude_agent.py"), "x"], env=env, capture_output=True)
            self.assertEqual(done.returncode, 2, done.stderr)

    def refusal(self, *sessions: dict, **env: str) -> str:
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ, env):
            for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
                if name not in env:
                    os.environ.pop(name, None)
            log = Path(tmp) / "log.jsonl"
            log.write_text("".join(json.dumps(s) + "\n" for s in sessions))
            return claude_agent.refusal(log)

    def test_included_usage_only(self) -> None:
        def used(share: float, overage: bool = False) -> dict:
            return {"rate_limit": {"isUsingOverage": overage, "unifiedWindows": {"five_hour": {"utilization": share}}}}

        self.assertEqual(self.refusal(), "")
        self.assertEqual(self.refusal(used(0.1)), "")
        self.assertIn("billed", self.refusal(used(0.1), used(0.1, overage=True)))
        self.assertIn("five_hour", self.refusal(used(0.8)))
        self.assertEqual(self.refusal(used(0.8), EVAL_USAGE_LIMIT="0.9"), "")
        self.assertIn("did not report", self.refusal({"rate_limit": None}))
        self.assertIn("API key", self.refusal(ANTHROPIC_API_KEY="x"))

    def test_the_result_and_the_usage_are_read_from_the_stream(self) -> None:
        stream = "\n".join(json.dumps(e) for e in (
            {"type": "system"}, {"type": "rate_limit_event", "rate_limit_info": {"isUsingOverage": False}},
            {"type": "result", "is_error": False, "result": "done", "total_cost_usd": 0.1}))
        read = claude_agent.read_stream(stream)
        self.assertEqual((read["result"], read["is_error"], read["rate_limit"]), ("done", False, {"isUsingOverage": False}))
        self.assertTrue(claude_agent.read_stream("not signed in")["is_error"])


class EvaluationRequiredTests(unittest.TestCase):
    """`scripts/eval_required.py`: a change to instructions comes with a result or a reason."""

    WORKFLOW = "core/workflows/build/SKILL.md"

    def test_when_an_evaluation_is_missing(self) -> None:
        for changed, description, missing in (
            (["README.md", "core/tools/status.py"], "", False),
            ([self.WORKFLOW], "", True),
            (["core/agents/reviewer.md"], "No evaluation: tbd", True),
            ([self.WORKFLOW], "<!-- No evaluation: only an example in the template -->", True),
            ([self.WORKFLOW], "Text.\r\n\r\nNo evaluation: it corrects a spelling mistake\r\n", False),
            ([self.WORKFLOW, "evals/results/2027-01-01-build.md"], "", False),
        ):
            with self.subTest(description or changed):
                self.assertEqual(bool(eval_required.missing_evaluation(changed, description)), missing)

    def test_the_template_alone_does_not_pass(self) -> None:
        template = (ROOT / ".github/pull_request_template.md").read_text()
        self.assertTrue(eval_required.missing_evaluation([self.WORKFLOW], template))


if __name__ == "__main__":
    unittest.main()
