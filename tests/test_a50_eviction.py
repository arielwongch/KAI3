import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from a50_eviction import MODES, objective


class EvictionTests(unittest.TestCase):
    def score(self, mode, victim=0, added=("a", "b"), net=1.5):
        return objective(dict(victim=victim, added=added, net=net), mode,
                         {"a": 2, "b": 1.5, "c": 2.5}, {0: 2, 1: 2}, {0: 2, 1: 1})

    def test_cost_per_removed_member(self):
        self.assertEqual(self.score("mixed"), (True, 1.5, False))
        self.assertEqual(self.score("per_message"), (True, -0.5, False))
        self.assertEqual(self.score("per_message", 1), self.score("mixed", 1))

    def test_unchanged_beats_net_loss(self):
        self.assertGreater(self.score("per_message", None, (), 0), self.score("per_message"))

    def test_one_addition_beats_several(self):
        free = self.score("per_message", None, ("b",), 1.5)
        self.assertGreater(free, self.score("per_message", added=("a", "b", "c"), net=3.5))

    def test_strictly_stronger_candidate_required(self):
        self.assertFalse(self.score("strongest")[0])
        self.assertTrue(self.score("strongest", added=("b", "c"))[0])

    def test_keep_prior_control(self):
        self.assertLess(self.score("no_eviction", net=9), self.score("no_eviction", None, (), 0))
        for mode in MODES:
            self.assertEqual(self.score(mode, None, ("b",)), (True, 1.5, True))

    def test_unknown_policy(self):
        with self.assertRaises(ValueError):
            self.score("invalid")
