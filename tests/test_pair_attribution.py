import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from pair_attribution import plans, cause


class AttributionTests(unittest.TestCase):
    def setUp(self):
        self.units = [set("ab"), set("cd"), set("ef")]
        self.keyword = {0: "a", 1: "c", 2: "e"}

    def choices(self, missing, cost=lambda _: 100):
        return plans(self.units, (0, 1), self.keyword, set(missing), cost)

    def test_distinct_causes(self):
        for missing, expected in (("a", "already_complete"), ("b", "member"),
                                  ("e", "pair"), ("f", "both"), ("be", "both"),
                                  ("acx", "beyond_pool_or_budget")):
            with self.subTest(missing=missing):
                options = self.choices(missing)
                counts = {m: len(ids & set(missing)) for m, ids in options.items()}
                self.assertEqual(cause(counts, len(missing)), expected)

    def test_no_two_members_of_one_pair(self):
        for option in self.choices("ab").values():
            self.assertLessEqual(len(option & set("ab")), 1)

    def test_skip_unmarked_and_respect_cost(self):
        cost = dict(a=300, b=501, c=300, d=299, e=300, f=100).__getitem__
        self.assertEqual(self.choices("bd", cost)["change_member"], set("bd"))
        self.assertEqual(self.choices("bc", cost)["change_member"], {"c"})
        self.assertEqual(self.choices("b", cost)["fixed"], set("ac"))
        self.assertEqual(self.choices("b", cost)["change_member"], {"b"})
