import unittest

from experiments.fact_memory.DateClarification import withhold, b8


class DateClarificationTests(unittest.TestCase):
    def test_withhold_disputed_dates(self):
        for prefix in ("As of day 4 or day 5", "Since day 0", "On day 9"):
            plan = withhold(b8.Turn(7,"user",prefix+", my gate pass was Gold."), ("gate pass",))
            self.assertFalse(plan.writes)
            self.assertFalse(plan.flag)
            self.assertEqual(plan.reason, "needs date clarification")

    def test_preserve_valid_correction(self):
        turn = b8.Turn(7,"user","As of day 4, my gate pass was Gold.")
        self.assertEqual(withhold(turn, ("gate pass",)).writes, (b8.Change("gate pass","Gold",4,7),))

    def test_non_date_review_unchanged(self):
        turn = b8.Turn(7,"user","My gate pass should read Flint.")
        self.assertEqual(withhold(turn, ("gate pass",)), b8.corrected(turn, ("gate pass",)))
