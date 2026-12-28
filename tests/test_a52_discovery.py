import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from a52_discovery import candidates, slates


class A52Discovery(unittest.TestCase):
    def setUp(self):
        self.scores = {j: 10-j for j in range(10)}

    def test_unseen_lexical_order_excludes_existing_and_prior(self):
        self.assertEqual(candidates([9, 17, 11, 8, 14, 13, 12, 15, 16], {17}, self.scores),
                         [11, 14, 13, 12])

    def test_top_eight_preserve_score_order_and_values(self):
        rows = slates(self.scores, {20: 8.5, 21: 2.8, 22: 0, 23: 7.5}, [8, 9])
        self.assertEqual(list(rows["mixed"]), list(range(8)))
        self.assertEqual(list(rows["compete"]), [0, 1, 20, 2, 23, 3, 4, 5])
        self.assertEqual(rows["compete"][20], 8.5)
        self.assertEqual(list(rows["in_pool"]), [0,1,2,3,4,5,8,9])
        self.assertTrue(all(len(s)==8 for s in rows.values()))

    def test_reserve_can_force_weak_hits(self):
        rows = slates(self.scores, {20: -9, 21: -2, 22: -3}, [9])
        self.assertEqual(list(rows["reserve"])[-2:], [21,22])
        self.assertEqual(list(rows["in_pool"])[-2:], [9,6])
        self.assertEqual(rows["mixed"], rows["compete"])

    def test_tie_at_cutoff_preserves_baseline(self):
        rows = slates(self.scores, {20: 3}, [0,1,9,8])
        self.assertEqual(rows["mixed"], rows["compete"])
        self.assertEqual(list(rows["reserve"])[-2:], [20,6])

    def test_no_hits_exactly_reproduces_controls(self):
        rows = slates(self.scores, {}, [0,1,2,7])
        self.assertTrue(all(row == rows["mixed"] for row in rows.values()))

    def test_fails_if_novel_candidate_already_scored(self):
        with self.assertRaises(AssertionError):
            slates(self.scores, {9: 99}, [])
