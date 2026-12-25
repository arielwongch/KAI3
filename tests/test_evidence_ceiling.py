import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from evidence_ceiling import best, witness
from transfer_review import ARMS, disputes


class CeilingTests(unittest.TestCase):
    def test_cost_and_pool(self):
        cost = dict(a=700, b=400, c=400, d=1).__getitem__
        self.assertEqual(best(set("abcd"), set("abc"), cost, 3), {"b", "c"})
        self.assertEqual(best(set("abc"), set("abc"), cost, 3, budget=399), set())

    def test_slots_and_pair_constraint(self):
        cost = dict(a=30, b=10, c=20).__getitem__
        pool = set("abc")
        self.assertEqual(best(pool, pool, cost, 2), {"b", "c"})
        self.assertEqual(best(pool, pool, cost, 2, dict(a=0, b=1, c=1)), {"a", "b"})
        self.assertEqual(best(pool, pool, cost, 3), pool)

    def test_witness_preserves_pair_and_order(self):
        entries = [SimpleNamespace(text=f"[{i}] user: test", metadata=dict(
            dialogue_id=i, session_index=0, timestamp="today")) for i in "abcde"]
        tok = SimpleNamespace(count=lambda text: len(text.split()))
        args = (entries, [{"a", "b"}, {"d", "e"}], {"d"}, {"c"}, tok)
        self.assertEqual(witness(*args, cap=30), (["c", "d", "e"], 9))
        self.assertIsNone(witness(*args, cap=20))

    def test_blind_selection(self):
        def rows(key, kind, failed):
            return [dict(key=key, kind=kind, mode=a, correct=int(a != failed),
                         identity=key + ("failure" if a == failed else "same")) for a in ARMS]
        data = rows("a", "single-session-preference", "first")
        data += rows("b", "temporal-reasoning", "first")
        data += rows("c", "temporal-reasoning", "whole")
        data += rows("d", "single-session-preference", None)
        selected = disputes(data)
        self.assertEqual(set(selected), {"asame", "afailure", "csame", "cfailure"})
        self.assertEqual(len(selected["asame"]), len(ARMS)-1)
        self.assertEqual(len(selected["csame"]), 1)
