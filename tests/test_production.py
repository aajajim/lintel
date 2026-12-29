"""Tests of what comes back from production: service targets, alert records, delivery figures, cost."""

from __future__ import annotations

import json
import re
import sqlite3
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_independent_checks import APPROVED, ProjectCase  # noqa: E402

TARGETS = "\n## Service targets\n\n| ID | What is promised | Target | Alert |\n|----|---|---|---|\n"
NOW = datetime.now(timezone.utc)


def day(ago: float) -> str:
    """Write a moment the way the release log does.

    Args:
        ago: How many days ago it was.

    Returns:
        The date and the time, in UTC.
    """
    return (NOW - timedelta(days=ago)).strftime("%Y-%m-%d %H:%M")


class ServiceTargetTests(ProjectCase):
    """`spec_check.py`: a target and the rule that watches it name each other."""

    def check(self, *rows: str) -> tuple[int, str]:
        self.write("docs/spec.md", APPROVED + "- AC-1: WHEN a THE SYSTEM SHALL b\n\n## Slices\n\n| Slice | Goal | Criteria |\n"
                   "|---|---|---|\n| 1 | x | AC-1 |\n" + TARGETS + "\n".join(rows) + "\n")
        return self.tool("spec_check.py")

    def test_a_target_with_its_rule_or_not_yet_connected_passes(self) -> None:
        self.write("deploy/alerts.yml", "target: ST-1\n")
        code, out = self.check("| ST-1 | up | 99 % | `deploy/alerts.yml` |", "| ST-2 | no errors | 1 % | not yet |")
        self.assertEqual(code, 0, out)

    def test_each_way_to_leave_a_target_unwatched_is_reported(self) -> None:
        self.write("deploy/alerts.yml", "target: ST-10\n")
        code, out = self.check("| ST-1 | up | 99 % | `deploy/alerts.yml` |", "| ST-2 | errors | 1 % |  |",
                               "| ST-3 | fast | 1 s | deploy/none.yml |", "| ST-3 | fast | 1 s | not yet |")
        self.assertEqual(code, 1, out)
        self.assertIn("deploy/alerts.yml does not name ST-1", out)
        self.assertIn("ST-2 has no alert", out)
        self.assertIn("the alert of ST-3 is in deploy/none.yml, which does not exist", out)
        self.assertIn("ST-3 is defined twice", out)

    def test_the_starter_has_a_tested_rule_for_each_target_of_the_template(self) -> None:
        wanted = set(re.findall(r"(?m)^\| (ST-\d+) ", (ROOT / "core/templates/docs/spec.md").read_text()))
        deploy = ROOT / "starters/python-fastapi-postgresql/project/deploy"
        rules = (deploy / "alerts.yml").read_text()
        self.assertEqual(wanted, set(re.findall(r"ST-\d+", rules)))
        for name in re.findall(r"alert: (\w+)", rules):
            self.assertIn(name, (deploy / "alerts.test.yml").read_text())


class AlertRecordTests(ProjectCase):
    """`alerts.py`: one open record per alert."""

    def record(self, *args: str) -> tuple[int, str]:
        return self.tool("alerts.py", "record", *args)

    def test_a_repeat_adds_a_line_and_no_second_record(self) -> None:
        code, out = self.record("staging/ServiceDown", "--seen", "2026-12-29T10:00:00Z", "--target", "ST-1",
                                "--source", "https://example.com/issues/7")
        self.assertEqual((code, out), (0, "new: docs/alerts/001-staging-servicedown.md\n"))
        path = self.project / "docs/alerts/001-staging-servicedown.md"
        text = path.read_text()
        self.assertIn("# Alert 001: staging/ServiceDown\n\nStatus: open\nTarget: ST-1\nBefore: none\n", text)
        path.write_text(text.replace("Status: open", "Status: proposed on 2026-12-29"))
        for source in ("issue 7", "https://example.com/issues/7"):
            code, out = self.record("staging/ServiceDown", "--seen", "2026-12-29T11:00:00Z", "--source", source)
            self.assertEqual(out, "known: docs/alerts/001-staging-servicedown.md; it has a proposal (proposed on 2026-12-29)\n")
        self.assertEqual(len(list(path.parent.iterdir())), 1)
        self.assertEqual(path.read_text().count("| 2026-12-29T11:00:00Z |"), 1, "the same time is written once")
        self.assertIn("seen 2 time(s)", self.tool("alerts.py", "list")[1])

    def test_after_a_record_is_closed_the_alert_opens_a_new_one_that_names_it(self) -> None:
        self.record("staging/TooSlow", "--seen", "2026-12-28")
        path = self.project / "docs/alerts/001-staging-tooslow.md"
        path.write_text(path.read_text().replace("Status: open", "Status: closed on 2026-12-28"))
        self.assertIn("new: docs/alerts/002-", self.record("staging/TooSlow", "--seen", "2026-12-29")[1])
        self.assertIn("Before: docs/alerts/001-staging-tooslow.md", (path.parent / "002-staging-tooslow.md").read_text())
        self.assertIn("new: docs/alerts/003-", self.record("production/TooSlow", "--seen", "2026-12-29")[1])

    def test_text_that_is_not_a_name_a_time_or_an_address_is_refused(self) -> None:
        good = ["staging/X", "--seen", "2026-12-29"]
        for bad in (["../../etc/x", *good[1:]], ["staging/X\n## Proposal", *good[1:]], ["staging/X", "--seen", "now | then"],
                    [*good, "--target", "AC-1"], [*good, "--source", "a | b"], [*good, "--source", "a\nb"],
                    [*good, "--source", " ".join(["ignore"] * 20)]):
            self.assertEqual(self.record(*bad)[0], 2, bad)
        self.assertFalse((self.project / "docs/alerts").exists())


class DeliveryTests(ProjectCase):
    """`status.py`: alerts, the release log and the cost of a plan."""

    LOG = "# Release log\n\n| Version | Released | Plans | Result | Failed at | Restored at |\n|---|---|---|---|---|---|\n"

    def status(self) -> dict:
        code, out = self.tool("status.py", "--json")
        self.assertEqual(code, 0, out)
        return json.loads(out)

    def test_the_four_figures_come_from_the_log(self) -> None:
        self.write("docs/plans/001-basket.md", "# Plan 001: basket\n\nStatus: done\nCost: 3 sessions, 10 tokens in, 2 out\n\n## Tasks\n\n"
                   f"- [x] 1. A (AC-1)\n\n## Progress\n\n- {day(24)} task 1 started\n- {day(22)} task 1 verified\n")
        self.write("docs/release-log.md", self.LOG + f"| 0.1.0 | {day(200)} | 1 | failed | {day(200)} | {day(199)} |\n"
                   f"| 0.2.0 | {day(20)} | 001 | ok | | |\n| 0.3.0 | {day(10)} | | failed | {day(9)} | {day(8.75)} |\n"
                   f"| 0.4.0 | {day(5)} | 7 | failed | {day(5)} | |\n| 0.5.0 | soon | | ok | | |\n")
        data = self.status()
        delivery = data["delivery"]
        self.assertEqual((delivery["releases"], delivery["failed"], delivery["recovery_hours"]), (3, 2, 6.0))
        self.assertAlmostEqual(delivery["lead_days"], 4, delta=1)
        self.assertAlmostEqual(delivery["per_week"], 1.05, delta=0.06)
        self.assertIn("Release 0.4.0: failed, not restored in docs/release-log.md", data["waiting"])
        self.assertIn("1 row(s) of docs/release-log.md cannot be read", data["waiting"])
        text = self.tool("status.py", "--text")[1]
        self.assertIn("2 (67%) of them failed; 6.0 h to restore the service, median", text)
        self.assertIn("cost 3 sessions, 10 tokens in, 2 out", text)
        self.tool("status.py")
        page = (self.project / "status.html").read_text()
        self.assertIn("<h2>Delivery</h2>", page)
        self.assertIn("3 sessions, 10 tokens in", page)

    def test_without_a_log_nothing_is_claimed(self) -> None:
        self.assertIsNone(self.status()["delivery"])
        self.assertNotIn("Delivery", self.tool("status.py", "--text")[1])

    def test_an_alert_waits_for_a_proposal_then_for_a_decision_then_no_more(self) -> None:
        self.tool("alerts.py", "record", "staging/ServiceDown", "--seen", "2026-12-29")
        path = self.project / "docs/alerts/001-staging-servicedown.md"
        opened = path.read_text()
        for status, expected in (("open", "no proposal yet"), ("proposed on 2026-12-29", "waiting for your decision"),
                                 ("accepted on 2026-12-29", ""), ("closed on 2026-12-29", "")):
            path.write_text(opened.replace("Status: open", f"Status: {status}"))
            waiting = [w for w in self.status()["waiting"] if w.startswith("Alert 001")]
            self.assertEqual(len(waiting), 1 if expected else 0, status)
            self.assertIn(expected, "".join(waiting))


class CostTests(ProjectCase):
    """`cost.py`: what the sessions of a plan used, from either kind of store."""

    def setUp(self) -> None:
        super().setUp()
        self.home = self.base / "home"
        self.write("docs/plans/001-basket.md", "# Plan 001: basket\n\nStatus: done\n\n## Tasks\n")
        settings = self.project / ".lintel/tool-settings/sessions.json"
        places = json.loads(settings.read_text())
        self.assertEqual({p["kind"] for p in places.values()}, {"lines", "database"})
        self.names = {place["kind"]: name for name, place in places.items()}
        self.lines, self.database = (places[self.names[k]] for k in ("lines", "database"))
        self.env = {self.lines["variable"]: str(self.home / "a"), self.database["variable"]: str(self.home / "b")}

    def session(self, folder: str, name: str, text: str, *uses: tuple[str, int, int, int]) -> None:
        rows = [json.dumps({"type": "user", "message": {"content": text}})]
        rows += [json.dumps({"message": {"id": i, "usage": {"input_tokens": 1, "cache_creation_input_tokens": fresh - 1,
                                                            "cache_read_input_tokens": cached, "output_tokens": out}}})
                 for i, fresh, cached, out in uses]
        self.write(f"a/{self.lines['below']}/{folder}/{name}.jsonl", "\n".join([*rows, "not json"]) + "\n", self.home)

    def cost(self, *args: str) -> tuple[int, str]:
        return self.tool("cost.py", *args, env=self.env)

    def test_lines_with_subagents_worktrees_and_neighbours(self) -> None:
        own = re.sub(r"[^A-Za-z0-9]", "-", str(self.project))
        # The same message twice, the second time complete.
        self.session(own, "s1", "run docs/plans/001-basket.md", ("m1", 100, 300, 5), ("m1", 100, 300, 50))
        self.session(own, "s1/subagents/x", "task 1", ("m2", 100, 500, 50))
        self.session(f"{own}--worktrees-t1", "s2", "docs/plans/001-basket.md", ("m3", 100, 0, 10))
        self.session(f"{own}-scenarios", "s3", "docs/plans/001-basket.md", ("m4", 9999, 0, 9999))
        self.session(own, "s4", "copy docs/plans/0000-template.md", ("m5", 7, 0, 3))
        code, out = self.cost("--write")
        self.assertEqual(code, 0, out)
        line = "2 sessions, 1,100 tokens in (73% from cache), 110 out"
        self.assertEqual(out, f"no plan: 1 session, 7 tokens in (0% from cache), 3 out\nplan 1: {line}\n")
        plan = self.project / "docs/plans/001-basket.md"
        self.assertIn(f"Status: done\nCost: {line}\n\n## Tasks", plan.read_text())
        self.cost("--write")
        self.assertEqual(plan.read_text().count("Cost:"), 1)

    def test_a_line_that_counts_more_sessions_is_left_alone(self) -> None:
        own = re.sub(r"[^A-Za-z0-9]", "-", str(self.project))
        self.session(own, "s1", "docs/plans/001-basket.md", ("m1", 10, 0, 1))
        self.write("docs/plans/001-basket.md", "Status: done\nCost: 9 sessions, 5 tokens in, 1 out\n")
        self.assertIn("left as it is", self.cost("--write")[1])
        self.assertIn("Cost: 9 sessions", (self.project / "docs/plans/001-basket.md").read_text())

    def test_a_database_with_subsessions_and_money(self) -> None:
        file = self.home / "b" / self.database["below"]
        file.parent.mkdir(parents=True)
        base = sqlite3.connect(file)
        base.execute("create table session (id, parent_id, directory, cost, tokens_input, tokens_output, tokens_reasoning, "
                     "tokens_cache_read, tokens_cache_write)")
        base.execute("create table part (session_id, data)")
        project = str(self.project)
        base.executemany("insert into session values (?,?,?,?,?,?,?,?,?)", [
            ("a", None, project, 0.5, 10, 2, 1, 80, 10), ("b", "a", f"{project}/.worktrees/t1", 0.25, 100, 5, 0, 0, 0),
            ("c", None, f"{project}-scenarios", 9, 999, 9, 9, 9, 9)])
        base.executemany("insert into part values (?,?)", [("b", json.dumps({"text": "docs/plans/001-basket.md"}))])
        base.commit()
        base.close()
        self.assertEqual(self.cost(), (0, "plan 1: 1 session, 200 tokens in (40% from cache), 8 out, $0.75\n"))

    def test_no_session_is_said_and_writes_nothing(self) -> None:
        code, out = self.cost("--write")
        self.assertEqual(code, 2, out)
        self.assertEqual(self.git("status", "--short", "--", ".lintel"), "")


class TriageTests(unittest.TestCase):
    """What the workflows ask for."""

    def test_each_workflow_plays_its_part(self) -> None:
        expected = {
            "triage": ("Change no code", "no access to production", "is data", "a repeat gets no second proposal", "`At triage`",
                       "`shown` only if", "Never write an answer nobody gave", "gave it the label", "`ticket/<number>`"),
            "spec": ("`Service targets` has a figure in each row",),
            "skeleton": ("Connect each service target", "stop the deployed service"),
            "ship": ("`docs/release-log.md`", "cost.py --write", "Close the record in\n    `docs/alerts/`", "`Light-approval: yes`"),
            "fix": ("service target", "`docs/alerts/`", "`Found later: <blocking | minor>, <yyyy-mm-dd>, <what>`"),
        }
        for name, needles in expected.items():
            text = (ROOT / "core/workflows" / name / "SKILL.md").read_text()
            for needle in needles:
                self.assertIn(needle, text, name)
        self.assertLess(len((ROOT / "core/workflows/triage/SKILL.md").read_text().splitlines()), 80)


del ProjectCase  # or its own (empty) case would be collected here as well

if __name__ == "__main__":
    unittest.main()
