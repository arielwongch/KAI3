import unittest

from experiments.fact_memory.ReviewQueue import Change, Turn, b5_review, b6_review, fixtures, schedule, score
from experiments.fact_memory.AmendmentGuard import preserve_amendment


class B6Review(unittest.TestCase):
    def decide(self, text, role="user"):
        return b6_review.decide(Turn(3, role, text), ["work pass", "name"])

    def test_withdrawal(self):
        for raw in ("I’ve parted ways with my work pass.", "My work pass is no more.",
                    "My work pass is out of use.", "I surrendered my work pass."):
            self.assertEqual(self.decide(raw).writes, (Change("work pass", None, 3, 3),))

    def test_unrelated_or_protected(self):
        for raw in ("I retired my work pass cover.", "The reader stopped near my work pass.",
                    "My work pass holder is obsolete.", "The printer for my work pass is dead.",
                    "Please don't retire my work pass.", "I might give up my work pass.",
                    "Have I surrendered my work pass?"):
            plan = self.decide(raw)
            self.assertFalse(plan.writes, raw)
            self.assertFalse(plan.flag, raw)
        self.assertFalse(self.decide("My work pass is no more.", "assistant").writes)

    def test_review_only(self):
        plan = self.decide("I turned in my work pass.")
        self.assertTrue(plan.flag)
        self.assertFalse(plan.writes)

    def test_regression_and_diagnostic(self):
        raw = "Revise my work pass to Ruby."
        self.assertTrue(self.decide(raw).flag)
        self.assertEqual(preserve_amendment(Turn(3, "user", raw), ["work pass"]).writes,
                         (Change("work pass", "Ruby", 3, 3),))

    def test_budget(self):
        plan = b5_review.Plan((), True, "")
        self.assertEqual(list(schedule([plan] * 24, "fifo")), [(1, 1), (9, 2), (17, 3)])
        self.assertEqual(list(schedule([plan] * 24, "immediate")), [(1, 1), (9, 9), (17, 17)])
        self.assertFalse(list(schedule([plan] * 24, "auto")))

    def test_delayed_review_does_not_change_past_or_erase_newer_fact(self):
        for restored in (True, False):
            events = []
            for d in range(1, 10):
                text, labels = "Hello.", []
                if d == 1 or (restored and d == 6):
                    text, labels = "My pass is Ash.", [("set", Change("pass", "Ash", d, d))]
                if d == 2:
                    text = "My pass is over the desk."
                if d == 3:
                    text, labels = "I turned in my pass.", [("withdrawal", Change("pass", None, d, d))]
                events.append((Turn(d, "user", text), labels))
            plans = [b6_review.decide(turn, ["pass"]) for turn, _ in events]
            audit = []
            counts = score(events, ["pass"], plans, "fifo", audit)
            self.assertEqual(audit[-1]["service_source"], 3)
            self.assertEqual(counts["stale_reads"], 3 if restored else 6)
            self.assertEqual(counts["useful"], int(not restored))
            self.assertFalse(audit[-1]["errors"])

    def test_all_histories(self):
        for group, key, fields, events in fixtures():
            plans = [b6_review.decide(t, fields) for t, _ in events]
            counts = score(events, fields, plans, "auto", [])
            self.assertEqual(counts["reads"], 48)
            self.assertEqual(counts["false_removals"], 0, (group, key))
            self.assertEqual(counts["erased"], 0, (group, key))


if __name__ == "__main__":
    unittest.main()
