import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from indirect_wording import select
from indirect_wording_audit import compare


def controls(user, mixed, choose_mixed):
    def result(hit):
        return dict(complete=hit, context=str(hit), found=hit, evicted=0, incoming=120, reader=1200)
    return dict(user=result(user), mixed=result(mixed),
                conditional=dict(result(mixed if choose_mixed else user), mixed=int(choose_mixed)))


class IndirectWordingTests(unittest.TestCase):
    def test_selection_order(self):
        keys = list("abcdefghijklmnopqrstuvwxyz")
        self.assertEqual(select(keys), select(keys[::-1]))
        self.assertEqual(len(set(select(keys))), 12)

    def test_route_only_regression(self):
        r = compare(controls(0, 1, True), controls(0, 1, False), "conditional")
        self.assertEqual((r["pack_delta"], r["route_delta"], r["losses"]), (0,-1,1))

    def test_pack_only_regression(self):
        r = compare(controls(0, 1, True), controls(0, 0, True), "conditional")
        self.assertEqual((r["pack_delta"], r["route_delta"], r["losses"]), (-1,0,1))

    def test_change_hidden_by_rerouting(self):
        r = compare(controls(0, 1, True), controls(1, 0, False), "conditional")
        self.assertEqual((r["pack_delta"], r["route_delta"], r["losses"]), (-1,1,0))

    def test_reject_wrong_control(self):
        after = controls(1, 0, False)
        after["conditional"]["context"] = "wrong"
        with self.assertRaises(AssertionError):
            compare(controls(1, 0, False), after, "conditional")
