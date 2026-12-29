"""`approval.py`: when the pipeline may merge without waiting for a person."""

from __future__ import annotations

import datetime
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_independent_checks import ProjectCase  # noqa: E402

ON = "# Light approval\n\nStatus: on\nTurned on by: Mona, 2026-12-01\nLimit: 2 in 7 days\n"
PLAN = ("# Plan 051: sort\n\nStatus: approved on 2026-12-20\n\n## Tasks\n\n- [ ] 1. Sort the list (AC-1). Done when: `check`\n\n"
        "## Out of scope\n\nNothing.\n\n## Progress\n")
SPEC = "# Spec\n\nStatus: approved\n\n- AC-1 The list is sorted.\n"


def review(number: int, *, verdict: str = "ready to merge", risk: str = "low", more: str = "", date: str = "2026-06-01") -> str:
    return f"# Review: plan {number:03d} x\n\nDate: {date}      Round: 1      Reviewer: reviewer\nVerdict: {verdict}\nRisk: {risk}      Because: small\n{more}"


class ApprovalTests(ProjectCase):
    """A change that may pass, then each thing that sends it to a person."""

    def setUp(self) -> None:
        super().setUp()
        for number in range(1, 51):
            self.write(f"docs/reviews/{number:03d}-x.md", review(number, risk="low" if number % 2 else "high"))
        self.write("docs/light-approval.md", ON)
        self.write("docs/plans/051-sort.md", PLAN)
        self.write("docs/spec.md", SPEC)
        self.write("src/list.py", "x = 1\n")
        self.commit()
        self.git("branch", "-M", "main")

    def on_main(self, path: str, text: str) -> None:
        """Change something on the main branch, before the change under test starts."""
        self.write(path, text)
        self.commit()

    def change(self, **more: str) -> None:
        """Build plan 51 on a branch, with its review record."""
        self.git("switch", "-qc", "work")
        self.write("src/list.py", "x = 2\n")
        self.write("docs/plans/051-sort.md", PLAN.replace("[ ]", "[x]").replace("Status: approved on", "Cost: 12 tokens\nStatus: approved on") + "\n- 2026-12-21 10:00 task 1 started\n")
        self.write("docs/spec.md", SPEC + "  Proved by: tests/test_list.py::test_sorted\n")
        self.write("docs/reviews/051-sort.md", review(51))
        self.write("docs/lessons.md", "nothing\n")
        for path, text in more.items():
            self.write(path.replace("__", "/").replace("_DOT_", "."), text)
        self.commit()

    def refused(self, *reasons: str) -> None:
        code, out = self.tool("approval.py")
        self.assertEqual(code, 1, out)
        for reason in reasons:
            self.assertIn(reason, out)
        self.assertEqual(out.count("\n  - "), len(reasons), out)

    def test_a_small_reviewed_change_passes(self) -> None:
        self.change()
        code, out = self.tool("approval.py")
        self.assertEqual(code, 0, out)
        self.assertIn("Light-approval: yes", out)

    def test_off_by_default_and_by_the_switch(self) -> None:
        template = (ROOT / "core/templates/on-demand/docs/light-approval.md").read_text()
        for text in (template, ON.replace("Status: on", "Status: off"), ""):
            self.git("switch", "-q", "main")
            self.git("branch", "-qD", "work") if "work" in self.git("branch") else None
            self.on_main("docs/light-approval.md", text + "\n")
            self.change()
            self.refused("light approval is not on")

    def test_a_change_cannot_turn_it_on_for_itself(self) -> None:
        self.on_main("docs/light-approval.md", ON.replace("Status: on", "Status: off"))
        self.change(docs__lessons_DOT_md="x")
        self.write("docs/light-approval.md", ON)
        self.commit()
        self.refused("light approval is not on")

    def test_a_change_cannot_raise_its_limit(self) -> None:
        self.change()
        self.write("docs/light-approval.md", ON.replace("2 in 7", "99 in 7"))
        self.commit()
        self.refused("risk high: touches what instructs or limits the agents", "touches docs/light-approval.md, which a person approves")

    def test_the_settings_say_who_and_how_many(self) -> None:
        self.on_main("docs/light-approval.md", "Status: on\nTurned on by: <name>\nLimit: many\n")
        self.change()
        self.refused("who turned it on", "has no limit")

    def test_the_limit(self) -> None:
        old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=9)).isoformat()
        for when in (old, "", ""):
            env = f"--date={when}" if when else "--date=now"
            self.git("commit", "-q", "--allow-empty", env, "-m", "Merge\n\nLight-approval: yes")
        self.change()
        self.refused("the limit is reached")

    def test_sensitive_changes_always_need_a_person(self) -> None:
        self.change()
        for path in ("src/auth/login.py", "src/invoice.py", "db/migrations/2_x.sql", "AGENTS.md", ".claude/agents/x.md", ".lintel/lifecycle.md",
                     ".github/workflows/ci.yml", "deploy/release.py", ".githooks/pre-commit", "tools/check.py", "Makefile", "requirements.txt"):
            with self.subTest(path):
                self.git("switch", "-qC", "one", "work")
                self.write(path, "x = 9\n")
                self.commit()
                code, out = self.tool("approval.py")
                self.assertEqual(code, 1, out)
                self.assertRegex(out, r"- risk (high|medium): ")

    def test_removing_a_mark_does_not_free_a_path(self) -> None:
        self.on_main("docs/architecture.md", "# A\n\n## Map\n\n| Path | What | Open first | Human reads |\n|---|---|---|---|\n| `src` | x | y | yes |\n")
        self.change(docs__architecture_DOT_md="# A\n\n## Map\n")
        self.refused("a path marked `Human reads`", "docs/architecture.md, which a person approves")

    def test_what_a_person_approves_is_not_changed(self) -> None:
        self.change(docs__decisions__new_DOT_md="x\n", docs__other_DOT_md="x\n")
        self.write("docs/spec.md", SPEC.replace("sorted", "shuffled"))
        self.write("docs/plans/051-sort.md", PLAN + "\n## Out of scope\n\nLess.\n")
        self.write("docs/plans/052-more.md", PLAN)
        self.write("docs/reviews/001-x.md", review(1, more="edited\n"))
        self.commit()
        self.refused("docs/decisions/new.md", "docs/other.md", "changes docs/spec.md, beyond", "what was approved in docs/plans/051-sort.md",
                     "docs/plans/052-more.md", "docs/reviews/001-x.md")

    def test_the_plan_was_approved_before(self) -> None:
        self.on_main("docs/plans/051-sort.md", PLAN.replace("approved on 2026-12-20", "draft"))
        self.change()
        self.refused("not the work of one plan that the main branch holds as approved")

    def test_the_latest_review_counts(self) -> None:
        self.change()
        self.write("docs/reviews/051-sort.md", review(51, verdict="not ready", risk="medium"))
        self.commit()
        self.refused("`Verdict: ready to merge`", "`Risk: low`")
        self.write("docs/reviews/051-sort-round-2.md", review(51))
        self.commit()
        self.assertEqual(self.tool("approval.py")[0], 0)
        self.write("docs/reviews/051-security.md", review(51, verdict="ready to merge | not ready"))
        self.commit()
        self.refused("docs/reviews/051-security.md does not say `Verdict")

    def test_no_review(self) -> None:
        self.change()
        self.git("rm", "-q", "docs/reviews/051-sort.md")
        self.commit()
        self.refused("no review record")

    def test_evidence_is_counted_per_plan(self) -> None:
        self.git("rm", "-q", "docs/reviews/050-x.md")
        self.on_main("docs/reviews/049-security.md", review(49))
        self.change()
        self.refused("49 of the 50 reviewed plans needed, 25 of them rated low")
        self.assertEqual(self.tool("approval.py", "--evidence")[0], 1)

    def test_one_defect_found_later_stops_it(self) -> None:
        self.on_main("docs/reviews/050-x.md", review(50, risk="high", more="Found later: blocking, 2026-07-01, wrong total\n"))
        self.on_main("docs/reviews/049-x.md", review(49, more="Found later: minor, 2026-07-01, a typo\n"))
        self.assertEqual(self.tool("approval.py", "--evidence")[0], 0, "neither counts")
        self.on_main("docs/reviews/049-x.md", review(49, more="Found later: blocking, 2026-07-01, wrong total\n"))
        self.change()
        self.refused("0 of the 50 reviewed plans needed since a blocking defect was found in a low-risk change (2026-07-01)")

    def test_a_profile_can_forbid_it(self) -> None:
        self.on_main(".lintel/profiles/rigor-regulated.md", (ROOT / "profiles/rigor/regulated/PROFILE.md").read_text())
        self.change()
        self.refused("the profile rigor-regulated does not allow it")

    def test_main_moved_and_work_left_over(self) -> None:
        self.change()
        self.git("switch", "-q", "main")
        self.on_main("src/other.py", "x = 1\n")
        self.git("switch", "-q", "work")
        self.write("left.txt", "x")
        code, out = self.tool("approval.py")
        self.assertEqual(code, 1)
        self.assertIn("not on top of the latest main branch", out)
        self.assertIn("something is not committed", out)

    def test_links_and_unreadable_files(self) -> None:
        self.change()
        (self.project / "data.bin").write_bytes(b"\0\1\2")
        self.commit()
        self.refused("data.bin cannot be read as text")
        (self.project / "docs/reviews/051-x.md").symlink_to("/etc/hostname")
        self.commit()
        code, out = self.tool("approval.py")
        self.assertEqual(code, 1)
        self.assertIn("docs/reviews/051-x.md is a link", out)


if __name__ == "__main__":
    unittest.main()
