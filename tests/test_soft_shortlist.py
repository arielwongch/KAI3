import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from soft_shortlist import MODES, shortlist


class SoftShortlistTests(unittest.TestCase):
    def test_bonus_at_cutoff(self):
        ranked = [(i, "assistant", 10-i) for i in range(8)] + [(8, "user", 2.75)]
        self.assertEqual(list(shortlist(ranked, "mixed")), list(range(8)))
        for mode, score in (("bonus", 3.25), ("bonus_list", 2.75)):
            chosen = shortlist(ranked, mode)
            self.assertEqual(list(chosen), [*range(7), 8])
            self.assertEqual(chosen[8], score)
            self.assertEqual(chosen[6], 4)

    def test_bonus_preserves_original_order_on_ties(self):
        ranked = [(1, "assistant", 3), (2, "user", 2.5)]
        self.assertEqual(list(shortlist(ranked, "bonus")), [1, 2])

    def test_rank_respects_distance_and_role_order(self):
        ranked = [(i, "assistant", 10-i) for i in range(8)] + [(8, "user", 2), (9, "user", 1)]
        chosen = shortlist(ranked, "rank")
        self.assertEqual(list(chosen), [*range(6), 8, 6])
        self.assertEqual(list(chosen.values()), list(range(10, 2, -1)))
        raw = shortlist(ranked, "rank_list")
        self.assertEqual(list(raw), list(chosen))
        self.assertEqual(raw[8], 2)
        self.assertEqual(raw[6], 4)

    def test_no_role_filter(self):
        for mode in MODES:
            for role in ("assistant", "user"):
                ranked = [(i, role, 10-i) for i in range(10)]
                self.assertEqual(list(shortlist(ranked, mode)), list(range(8)))

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            shortlist([], "invalid")
