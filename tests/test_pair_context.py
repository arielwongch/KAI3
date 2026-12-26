import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from pair_context import cost, select


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class PairContextTests(unittest.TestCase):
    def simulate(self, whole=(8, 7, 3, 9), reply=0, incoming=200, count=len, kept=(0, 2, 8)):
        entries = [entry(i, "assistant" if i % 2 else "user") for i in range(9)]
        pairs = [entries[i:i+2] for i in range(0, 9, 2)]
        turns = {f"{i}.0": 4-i for i in range(4)}
        turns.update({f"{i}.1": reply if i == 3 else 0 for i in range(4)})
        restored = dict(ids=list(kept), incoming=incoming, tokens=100, reader=90)
        return select(entries, pairs, [4], list(range(4)), dict(enumerate(whole)),
                      turns, restored, restored, "hiking", SimpleNamespace(count=count))

    def test_use_pair_but_append_only_user(self):
        rows, trace = self.simulate()
        self.assertEqual([d["pair_rank"] for d in trace], [4, 1])
        for row in rows.values():
            self.assertEqual(row["ids"], [0, 2, 6, 8])

    def test_tie_preserves_higher_user(self):
        rows, _ = self.simulate(whole=(9, 8, 3, 7))
        self.assertEqual(rows["blend"]["ids"], [0, 2, 4, 8])
        self.assertEqual(rows["pair"]["ids"], [0, 2, 6, 8])

    def test_reply_guard(self):
        rows, trace = self.simulate(reply=10)
        self.assertEqual(trace[1]["reply_higher"], 1)
        self.assertEqual(rows["guarded_blend"]["ids"], [0, 2, 4, 8])
        self.assertEqual(rows["blend"]["ids"], [0, 2, 6, 8])
        self.assertEqual(cost("guarded_blend", 2, 4, True), 6)

    def test_cap_before_ranking(self):
        rows, trace = self.simulate(incoming=790, count=lambda s: 10 if s.startswith("[6]") else 9)
        self.assertEqual(trace[1]["reason"], "incoming_cap")
        self.assertTrue(all(r["incoming"] == 800 for r in rows.values()))

    def test_no_extra_slot_after_restoration(self):
        rows, trace = self.simulate(kept=(0, 2, 4, 8))
        self.assertEqual(trace, [])
        self.assertTrue(all(r["ids"] == [0, 2, 4, 8] for r in rows.values()))

    def test_reader_cap(self):
        from unittest.mock import patch
        with patch("pair_context.render", return_value="a"*3201):
            rows, trace = self.simulate()
        self.assertEqual({d["reason"] for d in trace}, {"reader_cap"})
        self.assertTrue(all(r["ids"] == [0, 2, 8] for r in rows.values()))

