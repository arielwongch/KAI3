import json
import unittest

from experiments.fact_memory.ScheduledChanges import DEST, b8, evaluate, read, scheduled


class ScheduledChangeTests(unittest.TestCase):
    def parse(self, text, role="user"):
        return scheduled(b8.Turn(3, role, text), ("desk key",))

    def test_nested_ranges_and_expiry(self):
        journal = {
            1: self.parse("My desk key is Pine."),
            2: self.parse("From day 4 through day 7, my desk key will be Gold."),
            3: self.parse("From day 5 through day 6, my desk key will be Jet."),
        }
        self.assertEqual([read(journal, "desk key", t).value for t in range(3, 9)],
                         ["Pine", "Gold", "Jet", "Jet", "Gold", "Pine"])

    def test_same_start_uses_latest_known_source(self):
        text = "From day 8, my desk key will be "
        journal = {i: scheduled(b8.Turn(i, "user", text + value), ("desk key",))
                   for i, value in enumerate(("Pine", "Jet"), 1)}
        self.assertIsNone(read(journal, "desk key", 7))
        self.assertEqual(read(journal, "desk key", 8), b8.Change("desk key", "Jet", 8, 2))

    def test_disputed_dates(self):
        for prefix in ("From day 5 or day 6", "From day 5 through day 4", "From day 0"):
            plan = self.parse(prefix + ", my desk key will be Gold.")
            self.assertTrue(plan.clarify)
            self.assertFalse(plan.writes or plan.flag)
        self.assertTrue(self.parse("From day 7, my desk key was Pine.").clarify)

    def test_no_confirmation(self):
        for role, verb in (("assistant", "will"), ("user", "might")):
            plan = self.parse(f"From day 8, my desk key {verb} be Gold.", role)
            self.assertFalse(plan.writes or plan.flag or plan.clarify)

    def test_replay_and_unresolved(self):
        results = evaluate()
        self.assertEqual(json.loads(json.dumps(results)), json.loads((DEST / "results.json").read_bytes()))
        for runs in results.values():
            self.assertEqual(runs["fifo"]["scheduled"]["missed"], [7])
            self.assertEqual(runs["imperfect"]["scheduled"]["failed"], [5])
            self.assertEqual(runs["imperfect"]["scheduled"]["unserved"], [7])
            self.assertEqual(runs["imperfect"]["scheduled"]["missed"], [5, 7])
