import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from soft_speaker import expand, options, BONUS


def entry(i):
    return SimpleNamespace(metadata={"dialogue_id": i})


class SoftSpeakerTests(unittest.TestCase):
    def test_chronology_pool_tie_order_and_singleton(self):
        pairs = [[entry(0)], [entry(1), entry(2)], [entry(3), entry(4)], [entry(5)]]
        units, prior, owner, logits = expand(pairs, [3, 2], [1, 0], {0: 9, 1: 1},
                                              {"1.0": 3, "1.1": 4})
        self.assertEqual(prior, [4, 3])
        self.assertEqual(units[3], pairs[2])
        self.assertEqual(owner, {0: 0, 1: 1, 2: 1})
        self.assertEqual(list(logits.items()), [(1, 3), (2, 4), (0, 9)])

    def test_bonus_leaves_alternate_speaker_eligible(self):
        args = ({1: 4, 2: 3}, {1: 0, 2: 0}, lambda _: 100, {1: "assistant", 2: "user"})
        plain = options(*args, None)
        biased = options(*args, "user")
        self.assertEqual([ids for _, ids in biased], [(1,), (2,)])
        self.assertEqual(plain[0], biased[0])
        self.assertAlmostEqual(biased[1][0] - plain[1][0], BONUS)

    def test_two_slot_and_budget_boundaries(self):
        gains = {1: 4, 2: 3, 3: 2, 4: 1}
        cost = {1: 400, 2: 400, 3: 401, 4: 801}
        rows = options(gains, gains, cost.__getitem__, dict.fromkeys(gains, "user"), "assistant")
        self.assertEqual({ids for _, ids in rows}, {(1,), (2,), (3,), (1, 2)})

    def test_overlap_fails(self):
        with self.assertRaises(AssertionError):
            expand([[entry(0)]], [0], [0], {0: 1}, {})
