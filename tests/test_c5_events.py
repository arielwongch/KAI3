import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from c5_events import split, coverage, orders, reserve


class EventLookupTests(unittest.TestCase):
    def test_question_forms(self):
        for question in ("How many days between hiking and sailing?",
                         "How long from hiking to sailing?",
                         "Did hiking happen before or after sailing?",
                         "Which came first, hiking or sailing?"):
            self.assertEqual(split(question), ("hiking","sailing"))

    def test_fallback(self):
        for question in ("Which came first?", "List hiking and sailing.",
                         "How long between hiking and hiking?", "When was hiking?"):
            self.assertIsNone(split(question))

    def test_stronger_event_deferred(self):
        out,_ = orders([3,1,2],[1],[2], (1.,.5), lambda _:1, 1)
        self.assertEqual(out["weak"], [2,3,1])
        self.assertEqual(out["reserve"], [2,1,3])
        self.assertEqual(out["both"], out["reserve"])

    def test_empty_side_falls_back(self):
        out,chosen = orders([3,1,2],[1],[],(0,1),lambda _:1, 3)
        self.assertEqual(chosen,[])
        self.assertTrue(all(order==out["always"] for order in out.values()))

    def test_coverage_uses_single_pair(self):
        self.assertEqual(coverage("hiking boots", [{"hiking"},{"boots"}]),.5)
        self.assertEqual(coverage("boots", []),0)

    def test_two_distinct_pairs_or_none(self):
        self.assertEqual(reserve([0,1],[0,2],lambda _:1,2),[0,2])
        self.assertEqual(reserve([0],[0],lambda _:1,2),[])
        self.assertEqual(reserve([0],[1],lambda _:1,1),[])

    def test_recover_two_if_first_is_oversized(self):
        cost = [9,4,2].__getitem__
        out,chosen = orders([0,1,2],[0,1],[2],(0,1),cost,6)
        self.assertEqual(chosen,[1,2])
        self.assertEqual(out["reserve"], [1,2,0])

    def test_limit_six_per_side(self):
        self.assertEqual(reserve(list(range(7)),[7],lambda i: 1 if i >=6 else 9,2),[])
