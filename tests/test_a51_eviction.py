import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from a51_eviction import MODES, charge, objective


class IndividualEvictionTests(unittest.TestCase):
    def test_control_and_protected(self):
        self.assertEqual(charge(1., [3., .75], "mixed"), 1.)
        self.assertEqual(charge(1., [3., .75], "protected"), 3.)
        self.assertEqual(charge(2., [1., .75], "protected"), 2.)

    def test_aggregation(self):
        self.assertEqual(charge(2., [1., .75], "peak"), 1.)
        self.assertEqual(charge(2., [1., .75], "sum"), 1.75)
        for mode in MODES:
            self.assertEqual(charge(2., [1., .75], mode), charge(2., [.75, 1.], mode))

    def test_singleton(self):
        for mode in MODES:
            self.assertEqual(charge(1., [1.], mode), 1.)

    def test_replace_cost_exactly_once(self):
        for mode in MODES:
            whole = 1.5
            replacement = charge(whole, [1., 2.], mode)
            score = objective(dict(net=4.-whole, victim=0), {0:replacement-whole})
            self.assertEqual(score, (4.-replacement, False))

    def test_no_eviction_wins_tie(self):
        self.assertGreater(objective(dict(net=0.,victim=None), {}),
                           objective(dict(net=1.,victim=0), {0:1.}))

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            charge(1., [1.], "unknown")
