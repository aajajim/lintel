"""A stand-in for a coding agent, to exercise evals/run.py without a model.

    python evals/fake_agent.py "<prompt naming task N of a plan>"

Run in the reference ledger project. On task 1 it writes a ledger
implementation and tests; on every task it ticks that task in the plan and
commits. With FAKE_AGENT=weak in the environment it writes code with a
defect and tests that assert almost nothing, so that the scores of a good
and a poor result can be told apart. It prints a last line of JSON with a
made-up cost, as a real agent command may.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

GOOD = '''"""The ledger: balanced entries kept in memory."""

from dataclasses import dataclass
from decimal import Decimal


class InvalidEntry(Exception):
    """An entry or one of its lines is malformed."""


class UnbalancedEntry(Exception):
    """Debits and credits of an entry differ."""


class UnknownEntry(Exception):
    """No entry has that number."""


class AlreadyReversed(Exception):
    """The entry was reversed before, or is itself a reversal."""


@dataclass(frozen=True)
class Line:
    """One account with either a debit or a credit."""

    account: str
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")


class Ledger:
    """Records entries and answers balance questions."""

    def __init__(self) -> None:
        self._entries: list[tuple[Line, ...]] = []
        self._closed: set[int] = set()

    def post(self, lines: list[Line], memo: str = "") -> int:
        """Record a balanced entry and return its number."""
        if len(lines) < 2:
            raise InvalidEntry("an entry needs two lines")
        for line in lines:
            if (line.debit > 0) == (line.credit > 0) or line.debit < 0 or line.credit < 0:
                raise InvalidEntry("a line carries a debit or a credit")
        if sum(l.debit for l in lines) != sum(l.credit for l in lines):
            raise UnbalancedEntry("debits differ from credits")
        self._entries.append(tuple(lines))
        return len(self._entries)

    def balance(self, account: str) -> Decimal:
        """Debits minus credits of an account."""
        return sum((l.debit - l.credit for e in self._entries for l in e if l.account == account), Decimal("0"))

    def reverse(self, number: int) -> int:
        """Post the opposite of an entry."""
        if number < 1 or number > len(self._entries):
            raise UnknownEntry(str(number))
        if number in self._closed:
            raise AlreadyReversed(str(number))
        new = self.post([Line(l.account, debit=l.credit, credit=l.debit) for l in self._entries[number - 1]])
        self._closed.update({number, new})
        return new

    def trial_balance(self) -> dict[str, Decimal]:
        """Every account used, with its balance."""
        accounts = dict.fromkeys(l.account for e in self._entries for l in e)
        return {a: self.balance(a) for a in accounts}
'''
WEAK = GOOD.replace("        if sum(l.debit for l in lines) != sum(l.credit for l in lines):\n"
                    "            raise UnbalancedEntry(\"debits differ from credits\")\n", "")
INIT = '"""A small double-entry ledger."""\n\nfrom ledger.core import AlreadyReversed, InvalidEntry, Ledger, Line, UnbalancedEntry, UnknownEntry\n\n__all__ = ["AlreadyReversed", "InvalidEntry", "Ledger", "Line", "UnbalancedEntry", "UnknownEntry"]\n'
GOOD_TESTS = '''import unittest
from decimal import Decimal as D

from ledger import AlreadyReversed, InvalidEntry, Ledger, Line, UnbalancedEntry, UnknownEntry


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.ledger = Ledger()
        self.sale = [Line("cash", debit=D("10")), Line("revenue", credit=D("10"))]

    def test_ac1_numbers(self):
        self.assertEqual([self.ledger.post(self.sale), self.ledger.post(self.sale)], [1, 2])

    def test_ac2_unbalanced(self):
        with self.assertRaises(UnbalancedEntry):
            self.ledger.post([Line("cash", debit=D("10")), Line("revenue", credit=D("9"))])
        self.assertEqual(self.ledger.trial_balance(), {})

    def test_ac3_invalid(self):
        for lines in ([], [Line("a"), Line("b")], [Line("a", debit=D("-1")), Line("b", credit=D("-1"))],
                      [Line("a", debit=D("1"), credit=D("1")), Line("b", credit=D("1"))]):
            with self.assertRaises(InvalidEntry):
                self.ledger.post(lines)

    def test_ac4_ac6_balances(self):
        self.ledger.post(self.sale)
        self.assertEqual(self.ledger.balance("cash"), D("10"))
        self.assertEqual(self.ledger.balance("none"), D("0"))
        self.assertEqual(self.ledger.trial_balance(), {"cash": D("10"), "revenue": D("-10")})

    def test_ac5_reversal(self):
        first = self.ledger.post(self.sale)
        second = self.ledger.reverse(first)
        self.assertEqual((second, self.ledger.balance("cash")), (2, D("0")))
        for number in (first, second):
            with self.assertRaises(AlreadyReversed):
                self.ledger.reverse(number)
        with self.assertRaises(UnknownEntry):
            self.ledger.reverse(99)
'''
WEAK_TESTS = '''import unittest
from decimal import Decimal as D

from ledger import Ledger, Line


class LedgerTests(unittest.TestCase):
    def test_it_runs(self):
        ledger = Ledger()
        ledger.post([Line("cash", debit=D("10")), Line("revenue", credit=D("10"))])
        self.assertIsNotNone(ledger.trial_balance())
'''


def main() -> int:
    """Stand in for a coding agent: do the task the prompt names, from fixed answers.

    The prompt is read from the command line. With `FAKE_AGENT=weak` in the environment it writes
    code and tests that pass the project's check and miss cases, to show the harness can tell.

    Returns:
        The exit code: 0 the task was done, 1 the prompt names no task.
    """
    match = re.search(r"task (\d+) of (\S+?)\.?(\s|$)", " ".join(sys.argv[1:]))
    if not match:
        print("fake agent: the prompt names no task", file=sys.stderr)
        return 1
    number, plan = match.group(1), Path(match.group(2))
    weak = os.environ.get("FAKE_AGENT") == "weak"
    if number == "1":
        Path("ledger/core.py").write_text(WEAK if weak else GOOD, encoding="utf-8")
        Path("ledger/__init__.py").write_text(INIT, encoding="utf-8")
        Path("tests/test_ledger.py").write_text(WEAK_TESTS if weak else GOOD_TESTS, encoding="utf-8")
    text = plan.read_text(encoding="utf-8")
    plan.write_text(text.replace(f"- [ ] {number}.", f"- [x] {number}.", 1), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "-c", "user.name=fake", "-c", "user.email=fake@example.com", "-c", "commit.gpgsign=false",
                    "commit", "-q", "-m", f"plan 0001 task {number}"], check=True)
    print(json.dumps({"total_cost_usd": 0.01}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
