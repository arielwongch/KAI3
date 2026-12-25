import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from pair_cost import options
from pair_cost_audit import passed
from soft_speaker import options as neutral


class PairCostTests(unittest.TestCase):
    def setUp(self):
        self.owner = {0: 7, 1: 7, 2: 9}
        self.logits = {0: -2, 1: 1, 2: 0}
        self.cost = {0: 200, 1: 200, 2: 600}

    def test_message_matches_neutral(self):
        gains = {0: 2.4, 1: 4, 2: 3}
        args = gains, self.owner, self.cost.__getitem__
        self.assertEqual(options(*args, self.logits, 1, False),
                         neutral(*args, dict.fromkeys(gains, "user"), None))

    def test_member_breaks_equal_cost_tie(self):
        rows = options({7: 4, 9: 3}, self.owner, self.cost.__getitem__, self.logits, 1, True)
        self.assertEqual(rows[0][1], (1, 2))
        self.assertEqual(rows[1][1], (0, 2))
        self.assertEqual(rows[0][0], rows[1][0])
        self.assertNotIn((0, 1), [ids for _, ids in rows])

    def test_weight_does_not_change_budget(self):
        self.cost[1] = 201
        args = {7: 4, 9: 3}, self.owner, self.cost.__getitem__, self.logits
        regular = dict((ids, value) for value, ids in options(*args, 1, True))
        high = dict((ids, value) for value, ids in options(*args, 2, True))
        self.assertEqual(set(regular), set(high))
        self.assertNotIn((1, 2), high)
        self.assertEqual(regular[0, 2] - high[0, 2], 1)
        self.assertEqual(regular[0,] - high[0,], .25)

    def test_gate_requires_both_phrasings(self):
        spec = dict(min_complete=35, max_evicted=2, min_recovered=16, min_each_wording=5)
        rows = [dict(group=g, mode="test", complete=35, evicted=2, assistant_recovered=n)
                for g, n in zip(("primary", "stress", "matched_stress", "rewrite_stress"), (0, 16, 5, 5))]
        self.assertTrue(passed(rows, "test", spec))
        rows[-1]["assistant_recovered"] = 4
        self.assertFalse(passed(rows, "test", spec))
