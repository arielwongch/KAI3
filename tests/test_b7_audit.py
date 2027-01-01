import unittest

from experiments.fact_memory.ReviewScheduling import Change, Turn, b5_review, histories, preserve_amendment, replay, scope
from experiments.fact_memory.ReviewQueue import fixtures


class B7Audit(unittest.TestCase):
    def test_old_amendments(self):
        seen = 0
        for _, _, fields, events in fixtures():
            for turn, _ in events:
                prior = b5_review.decide(turn, fields)
                if prior.reason == "direct amendment":
                    seen += 1
                    self.assertEqual(preserve_amendment(turn, fields), prior)
        self.assertGreater(seen, 0)

    def test_fresh_guard(self):
        for fields, rows in histories():
            hits, stats = replay(fields, rows, preserve_amendment)
            old, baseline = replay(fields, rows, b5_review.decide)
            self.assertTrue(old < hits)
            self.assertEqual(stats.get("erased", 0), 0)
            self.assertLessEqual(stats["stale_on_day"], baseline["stale_on_day"])

    def test_scope_and_exact_dates(self):
        fields = ["pass", "code"]
        self.assertIsNone(scope(Turn(4, "user", "My pass and code."), fields))
        self.assertEqual(scope(Turn(4, "user", "On day 2 my pass was A."), fields), ("pass", 2))
        rows = [("Hello.",), ("My pass was A on day 1.", "pass", "A", 1)]
        for change in (Change("pass", "A", 2, 2), Change("pass", "A", 1, 1)):
            def wrong(turn, fields):
                return b5_review.Plan((change,) if turn.day == 2 else (), False, "")
            self.assertNotIn((2, "pass"), replay(fields, rows, wrong)[0])

    def test_preserve_history_and_other_field(self):
        fields, rows = list(histories())[1]
        for mode, sources in (("fifo", [1, 3, 4]), ("skip", [1, 4, 15])):
            hits, stats = replay(fields, rows, preserve_amendment, mode)
            self.assertEqual(stats["service"], list(zip([1, 9, 17], sources)))
            self.assertNotIn((8, fields[0]), hits)
            self.assertEqual((9, fields[0]) in hits, mode == "skip")
            self.assertEqual(stats["delayed_fixes"], 2)
        rows[4] = ("My ferry route was Easton on day 2.", "ferry route", "Easton", 2)
        self.assertEqual(replay(fields, rows, preserve_amendment, "skip")[1]["service"][1], (9, 3))


if __name__ == "__main__":
    unittest.main()
