import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from contextual_pairs import links, passages, bonuses, select, BONUS
from unittest.mock import patch


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class ContextualPairTests(unittest.TestCase):
    def test_order_session_and_distance(self):
        entries = [entry(i, "user") for i in range(11)]
        entries[10].metadata["session_index"] = 1
        edges = links(entries, {10: 9, 9: 8, 8: 3, 0: 1})
        self.assertEqual(set(edges), {(0, 8), (0, 9), (8, 9)})
        self.assertEqual(passages(entries, edges, lambda e: str(e.metadata["dialogue_id"])),
                         {"0.8": "0\n8", "8.9": "8\n9"})

    def test_only_positive_lift(self):
        weights = bonuses({0: -3, 1: -1, 2: 2}, {(0, 1): (0, 1), (0, 2): (0, 2)},
                          {"0.1": 0, "0.2": 1})
        self.assertGreater(weights["joint"][0, 1], 0)
        self.assertEqual(weights["joint"][0, 2], 0)
        self.assertFalse(weights["neighbor8"])

    def test_far_apart_only_session(self):
        w = bonuses({4: 0, 18: 1}, {(4, 18): (4, 18)}, {})
        self.assertEqual(w["session"][4, 18], BONUS)
        self.assertFalse(w["nearby"])
        self.assertFalse(w["joint"])

    def test_only_co_selected_pairs_receive_bonus(self):
        entries = [entry(i, "user") for i in range(4)]
        opts = [dict(added=(1, i), net=v, keep={0, 1, i}, victim=None)
                for i,v in [(2, 1.), (3, .98)]]
        with patch("shortlist_search.render", return_value="ok"):
            row, _, _ = select(opts, entries, SimpleNamespace(count=len), {(0, 3): 5})
            self.assertEqual(row["added"], (1, 2))
            row, _, score = select(opts, entries, SimpleNamespace(count=len), {(1, 3): .05})
            self.assertEqual(row["added"], (1, 3))
            self.assertAlmostEqual(score, 1.03)

    def test_infeasible_boosted_pair(self):
        entries = [entry(i, "user") for i in range(3)]
        opts = [dict(added=(1, 2), net=1., keep={0, 1, 2}, victim=None),
                dict(added=(2,), net=2., keep={0, 2}, victim=None)]
        with patch("shortlist_search.render", side_effect=lambda e, ids: "x"*(1200*len(ids))):
            row, tested, _ = select(opts, entries, SimpleNamespace(count=len), {(1, 2): 10.})
        self.assertEqual((row["added"], tested), ((2,), 2))
