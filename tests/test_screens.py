"""Tests for what a person sees before the code (`screens.py`) and tries before the merge (a plan's test book)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_install import load, run  # noqa: E402

INDEX = """# Screens

Status: {status}

## Screens

| Screen | File | Criteria | States left out |
|---|---|---|---|
| Orders | orders.html | AC-1 | none |
| New order | new-order.html | AC-2 | empty: a form is never empty; loading: nothing is fetched |
"""
ORDERS = """<h1>Orders</h1><a href="#" data-go="new-order">New order</a>
<table data-state="ready"><tr><td>Zo\u00eb & Sons</td></tr></table>
<p data-state="empty">No order yet.</p><p data-state="loading">Loading</p><p data-state="error">Try again.</p>
"""
NEW = """<h1>New order</h1><form><label>Item <input></label><button data-go="orders">Save</button>
<button data-go="new-order:error">Save nothing</button></form><p data-state="error">Name an item.</p>
"""
SPEC = """# Spec: Shop

Status: approved on 2026-12-29

## Acceptance criteria

- AC-1: WHEN orders exist THE SYSTEM SHALL list them
- AC-2: WHEN an item is named THE SYSTEM SHALL create an order

## Slices

| # | What the user can do | Criteria |
|---|---|---|
| 1 | order | AC-1, AC-2 |
"""
PLAN = """# Plan 0001: Order

Status: approved on 2026-12-29
Criteria: AC-1, AC-2
{book}

## Tasks

- [x] 1. Order (AC-1, AC-2)

## Progress
"""
FOLDER = "docs/trials/0001-order"
BOOK = {"release": "shop-plan-0001", "title": "Order", "not_tried": {"AC-2": "only the database shows it"},
        "scenarios": [{"id": "S-01", "title": "List", "criteria": ["AC-1"], "steps": ["Open Orders"], "expected": "One line."},
                      {"id": "S-02", "title": "Empty list", "criteria": ["AC-1"], "steps": ["Delete it"], "expected": "A message."}]}


class Case(unittest.TestCase):
    """A project with an approved spec."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.project = Path(self._tmp.name) / "shop"
        self.project.mkdir()
        code, out = run(self.project, "--profiles", "frontend/angular")
        self.assertEqual(code, 0, out)
        self.write("docs/spec.md", SPEC)
        self.write("docs/brief.md", "# Brief: Shop\n\nStatus: approved on 2026-12-29\n")

    def write(self, rel: str, text: str) -> None:
        path = self.project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def tool(self, name: str, *args: str) -> tuple[int, str]:
        done = subprocess.run([sys.executable, "-I", f".lintel/tools/{name}", *args], cwd=self.project,
                              capture_output=True, text=True, encoding="utf-8")
        return done.returncode, done.stdout + done.stderr

    def status(self) -> dict:
        code, out = self.tool("status.py", "--json")
        self.assertEqual(code, 0, out)
        return json.loads(out)


class ScreensTests(Case):
    def draw(self, status: str = "draft") -> None:
        self.write("docs/screens/README.md", INDEX.format(status=status))
        self.write("docs/screens/orders.html", ORDERS)
        self.write("docs/screens/new-order.html", NEW)
        self.write("docs/screens/style.css", ":root { --ink: #111 }\nh1 { color: var(--ink) }\n")

    def test_the_page_holds_everything_and_reaches_nothing(self) -> None:
        self.draw()
        code, out = self.tool("screens.py")
        self.assertEqual(code, 0, out)
        page = (self.project / "screens.html").read_text(encoding="utf-8")
        self.assertIn("Zo\u00eb", page)
        self.assertIn("default-src 'none'", page)
        self.assertNotRegex(page, r"(?:src|href)=\"https?:")
        self.assertEqual(page.count("</script>"), 2, "a screen's text must not close the page's script")

    def test_without_screens_it_says_so(self) -> None:
        self.assertEqual(self.tool("screens.py")[0], 2)

    def test_each_mistake_is_named(self) -> None:
        mistakes = [
            ("orders.html", ORDERS.replace('data-state="empty"', ""), "no empty state"),
            ("orders.html", ORDERS.replace('"loading"', '"waiting"'), "`waiting` is not a state"),
            ("orders.html", ORDERS.replace('data-go="new-order"', 'data-go="basket"'), "`basket`, which is no screen"),
            ("orders.html", ORDERS + "<script>go()</script>", "<script> does not belong"),
            ("orders.html", ORDERS + '<button onclick="go()">x</button>', "`onclick` runs a script"),
            ("orders.html", ORDERS + '<img src="//cdn.example.com/a.png">', "needs the network"),
            ("orders.html", "", "missing, empty"),
            ("extra.html", "<p>x</p>", "not in the table"),
            ("style.css", "@import 'x.css';", "reaches outside the page"),
            ("README.md", INDEX.format(status="draft").replace("AC-2", "AC-9"), "AC-9, which the spec does not define"),
            ("README.md", INDEX.format(status="draft").replace("new-order.html", "../spec.html"), "not an .html file in docs/screens/"),
        ]
        for name, text, message in mistakes:
            with self.subTest(message):
                self.draw()
                self.write(f"docs/screens/{name}", text)
                code, out = self.tool("spec_check.py", "--drafts")
                self.assertEqual(code, 1, out)
                self.assertIn(message, out)
                (self.project / "docs/screens/extra.html").unlink(missing_ok=True)

    def test_a_draft_is_judged_once_approved(self) -> None:
        self.draw()
        self.write("docs/screens/orders.html", "")
        self.assertEqual(self.tool("spec_check.py")[0], 0)
        self.write("docs/screens/README.md", INDEX.format(status="approved on 2026-12-29"))
        self.assertEqual(self.tool("spec_check.py")[0], 1)

    def test_the_next_step_waits_for_the_screens(self) -> None:
        self.assertTrue(self.status()["next"]["do"].startswith("/screens"))
        self.draw()
        data = self.status()
        self.assertIn("approve the screens", data["next"]["do"])
        self.assertTrue(any("Screens are a draft" in item for item in data["waiting"]))
        self.draw("approved on 2026-12-29")
        self.assertIn("/skeleton", self.status()["next"]["do"])

    def test_a_project_without_a_front_end_is_not_asked_for_screens(self) -> None:
        status = load("lintel_status", ROOT / "core/tools/status.py")
        manifest = self.project / ".lintel/manifest.json"
        manifest.write_text(manifest.read_text().replace('"frontend/angular"', '"backend/python-fastapi"'))
        self.assertIn("/skeleton", status.collect(self.project)["next"]["do"])


class TestBookTests(Case):
    def setUp(self) -> None:
        super().setUp()
        self.write("docs/reviews/0001-order.md", "# Review\n\nVerdict: ready to merge\n")
        self.plan(f"Test book: {FOLDER}/")

    def plan(self, line: str) -> None:
        self.write("docs/plans/0001-order.md", PLAN.format(book=line))

    def answer(self, round_number: int, **answers: str) -> None:
        self.write(f"{FOLDER}/results/r{round_number}.json", json.dumps({
            "release": BOOK["release"], "round": round_number, "tester": "Ana", "exported": f"2026-12-2{round_number}",
            "results": [{"id": sid.replace("_", "-"), "status": how, "comment": "x"} for sid, how in answers.items()]}))

    def step(self) -> tuple[str, str]:
        data = self.status()
        return data["plans"][0]["book"]["state"], data["next"]["do"]

    def test_from_the_page_to_the_merge(self) -> None:
        self.assertEqual(self.step(), ("to prepare", "/try, for plan 0001 (Order)"))
        self.write(f"{FOLDER}/scenarios.json", json.dumps(BOOK))
        self.assertEqual(self.tool("uat_book.py", FOLDER)[0], 0)
        state, step = self.step()
        self.assertEqual(state, "to try")
        self.assertIn("uat-test-book.html", step)
        self.answer(1, S_01="pass", S_02="fail")
        self.assertEqual(self.step()[0], "to sort")
        self.assertEqual(self.tool("uat_book.py", FOLDER, "--only", "S-02", "--round", "2")[0], 0)
        state, step = self.step()
        self.assertEqual(state, "to try")
        self.assertIn("round-2.html", step)
        self.answer(2, S_02="pass")
        self.assertEqual(self.step(), ("accepted", "Approve the merge of plan 0001 (Order), then /ship"))
        self.assertEqual(self.tool("status.py")[0], 0)
        page = (self.project / "status.html").read_text(encoding="utf-8")
        self.assertIn(f'href="{FOLDER}/uat-test-book-round-2.html"', page)

    def test_a_page_partly_answered_is_still_to_try(self) -> None:
        self.write(f"{FOLDER}/scenarios.json", json.dumps(BOOK))
        self.tool("uat_book.py", FOLDER)
        self.answer(1, S_01="pass")
        self.assertEqual(self.step()[0], "to try")

    def test_a_person_may_accept_what_is_left(self) -> None:
        self.plan(f"Test book: {FOLDER}/, accepted on 2026-12-29 by Ana: S-02 can wait")
        self.assertEqual(self.step()[0], "accepted")

    def test_none_and_an_older_plan_ask_for_nothing(self) -> None:
        for line in ("Test book: none: a rename", "", "Test book: docs/trials/NNN-name/ | none: <why>"):
            with self.subTest(line):
                self.plan(line)
                data = self.status()
                self.assertIsNone(data["plans"][0]["book"])
                self.assertIn("Try what plan 0001", data["next"]["do"])

    def test_a_criterion_is_tried_or_left_out_with_a_reason(self) -> None:
        self.write(f"{FOLDER}/scenarios.json", json.dumps(BOOK))
        code, out = self.tool("spec_check.py")
        self.assertEqual(code, 0, out)
        self.write(f"{FOLDER}/scenarios.json", json.dumps({**BOOK, "not_tried": {}}))
        code, out = self.tool("spec_check.py")
        self.assertEqual(code, 1)
        self.assertIn("AC-2 is neither tried nor under `not_tried`", out)
        self.write(f"{FOLDER}/scenarios.json", json.dumps({**BOOK, "not_tried": {"AC-2": ""}}))
        self.assertEqual(self.tool("uat_book.py", FOLDER)[0], 2)

    def test_an_unreadable_book_is_reported_not_raised(self) -> None:
        for text in ("{not json", "[]", '{"release": "x"}', '{"release": "x", "scenarios": [1]}'):
            with self.subTest(text):
                self.write(f"{FOLDER}/scenarios.json", text)
                self.assertIn("/try", self.status()["next"]["do"])
                code, out = self.tool("spec_check.py")
                self.assertEqual(code, 1)
                self.assertIn("cannot be read", out)

    def test_looking_at_the_status_writes_no_screenshot(self) -> None:
        self.write(f"{FOLDER}/scenarios.json", json.dumps(BOOK))
        self.answer(1, S_01="fail")
        self.status()
        self.assertFalse((self.project / FOLDER / "results/screenshots").exists())


if __name__ == "__main__":
    unittest.main()
