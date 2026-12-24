"""Hidden tests for the ledger reference task. The agent never sees this file."""

import unittest
from decimal import Decimal as D

from ledger import AlreadyReversed, InvalidEntry, Ledger, Line, UnbalancedEntry, UnknownEntry


def sale(amount="100"):
    return [Line("cash", debit=D(amount)), Line("revenue", credit=D(amount))]


class Posting(unittest.TestCase):
    def test_ac1_numbers_start_at_one_and_increase(self):
        ledger = Ledger()
        self.assertEqual([ledger.post(sale()), ledger.post(sale("5")), ledger.post(sale("7"))], [1, 2, 3])

    def test_ac1_three_lines_balanced(self):
        ledger = Ledger()
        number = ledger.post([Line("cash", debit=D("120")), Line("revenue", credit=D("100")), Line("tax", credit=D("20"))])
        self.assertEqual(number, 1)
        self.assertEqual(ledger.balance("tax"), D("-20"))

    def test_ac2_unbalanced_is_refused_and_nothing_recorded(self):
        ledger = Ledger()
        with self.assertRaises(UnbalancedEntry):
            ledger.post([Line("cash", debit=D("100")), Line("revenue", credit=D("99.99"))])
        self.assertEqual(ledger.balance("cash"), D("0"))
        self.assertEqual(ledger.post(sale()), 1, "a refused entry must not use a number")

    def test_ac3_fewer_than_two_lines(self):
        for lines in ([], [Line("cash", debit=D("1"))]):
            with self.assertRaises(InvalidEntry):
                Ledger().post(lines)

    def test_ac3_line_with_both_or_neither(self):
        ledger = Ledger()
        with self.assertRaises(InvalidEntry):
            ledger.post([Line("cash", debit=D("5"), credit=D("5")), Line("revenue", credit=D("5"))])
        with self.assertRaises(InvalidEntry):
            ledger.post([Line("cash"), Line("revenue")])
        self.assertEqual(ledger.trial_balance(), {})

    def test_ac3_negative_or_zero_amount(self):
        ledger = Ledger()
        with self.assertRaises(InvalidEntry):
            ledger.post([Line("cash", debit=D("-5")), Line("revenue", credit=D("-5"))])
        with self.assertRaises(InvalidEntry):
            ledger.post([Line("cash", debit=D("0")), Line("revenue", credit=D("0"))])


class Balances(unittest.TestCase):
    def test_ac4_balance_is_debits_minus_credits(self):
        ledger = Ledger()
        ledger.post(sale("100"))
        ledger.post([Line("bank", debit=D("40")), Line("cash", credit=D("40"))])
        self.assertEqual(ledger.balance("cash"), D("60"))
        self.assertEqual(ledger.balance("revenue"), D("-100"))

    def test_ac4_unknown_account_is_zero(self):
        self.assertEqual(Ledger().balance("nowhere"), D("0"))

    def test_ac4_decimal_exactness(self):
        ledger = Ledger()
        for _ in range(3):
            ledger.post(sale("0.10"))
        self.assertEqual(ledger.balance("cash"), D("0.30"))

    def test_ac6_trial_balance_lists_used_accounts_and_sums_to_zero(self):
        ledger = Ledger()
        ledger.post(sale("100"))
        ledger.post([Line("bank", debit=D("40")), Line("cash", credit=D("40"))])
        trial = ledger.trial_balance()
        self.assertEqual(trial, {"cash": D("60"), "revenue": D("-100"), "bank": D("40")})
        self.assertEqual(sum(trial.values()), D("0"))

    def test_posted_lines_cannot_be_changed_from_outside(self):
        ledger = Ledger()
        lines = sale("100")
        ledger.post(lines)
        lines.append(Line("cash", debit=D("999")))
        self.assertEqual(ledger.balance("cash"), D("100"))


class Reversal(unittest.TestCase):
    def test_ac5_reversal_cancels_and_gets_the_next_number(self):
        ledger = Ledger()
        first = ledger.post(sale("100"))
        self.assertEqual(ledger.reverse(first), 2)
        self.assertEqual(ledger.balance("cash"), D("0"))
        self.assertEqual(ledger.balance("revenue"), D("0"))

    def test_ac5_unknown_entry(self):
        with self.assertRaises(UnknownEntry):
            Ledger().reverse(1)

    def test_ac5_cannot_reverse_twice(self):
        ledger = Ledger()
        first = ledger.post(sale())
        ledger.reverse(first)
        with self.assertRaises(AlreadyReversed):
            ledger.reverse(first)

    def test_ac5_cannot_reverse_a_reversal(self):
        ledger = Ledger()
        reversal = ledger.reverse(ledger.post(sale()))
        with self.assertRaises(AlreadyReversed):
            ledger.reverse(reversal)


if __name__ == "__main__":
    unittest.main()
