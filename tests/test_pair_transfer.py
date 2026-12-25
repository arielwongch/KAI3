import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from test_independent_transfer import example
from independent_transfer import select
from pair_transfer_audit import paired, opportunity


class TransferTests(unittest.TestCase):
    def test_all_remaining(self):
        old = example("old", "a")
        duplicate = example("duplicate", "b")
        duplicate["haystack_sessions"] = old["haystack_sessions"]
        samples = [old, duplicate, example("one", "x"), example("two", "y")]
        found = select(samples, ["old"], None)
        self.assertEqual(set(found), {"one", "two"})
        self.assertEqual(found, select(samples[::-1], ["old"], None))
        self.assertEqual(select(samples, ["old", *found], None), [])

    def rows(self, a, b):
        return [dict(key=i, mode=mode, complete=value, reader=100+i, incoming=10)
                for mode, values in (("three", a), ("blend", b)) for i, value in enumerate(values)]

    def test_paired_counts(self):
        out = paired(self.rows([0]*5+[1], [1]*6), "blend")
        self.assertEqual((out["wins"], out["losses"], out["ties"]), (5, 0, 1))
        self.assertEqual(out["exact_two_sided"], 0.0625)
        self.assertEqual(paired(self.rows([1], [1]), "blend")["exact_two_sided"], 1.0)

    def test_reject_unmatched(self):
        with self.assertRaises(AssertionError):
            paired(self.rows([0, 1], [0]), "blend")

    def test_optional_ceiling(self):
        rows = [dict(r, found=2+r["complete"], required=3, optional=1, evicted=0)
                for r in self.rows([0], [1])]
        trace = [dict(three=1, blend=0, mark=0, reason="feasible"),
                 dict(three=0, blend=1, mark=1, reason="feasible")]
        result = opportunity(rows, trace)
        self.assertEqual((result["mixed"], result["best_complete"]), (1, 1))
        trace[-1]["reason"] = "reader_cap"
        with self.assertRaises(AssertionError):
            opportunity(rows, trace)

    def test_no_optional_candidate(self):
        rows = [dict(r, found=2, required=3, optional=0, evicted=1) for r in self.rows([0], [0])]
        result = opportunity(rows, [])
        self.assertEqual((result["mixed"], result["best_found"]), (0, 2))

