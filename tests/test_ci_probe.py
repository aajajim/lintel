import unittest


class Probe(unittest.TestCase):
    def test_ci_reports_a_failing_test(self) -> None:
        self.fail("deliberate failure, reverted in the next commit")
