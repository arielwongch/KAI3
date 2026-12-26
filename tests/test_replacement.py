import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from replacement import select
from unittest.mock import patch


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class ReplacementTests(unittest.TestCase):
    def run_policy(self, score=4, capacity=4, question="hiking", reader_limit=10):
        entries = [entry(i, "user") for i in range(6)]
        entries[2].text += " photography"
        pairs = [[entries[0]], [entries[1]], entries[2:4], [entries[4]], [entries[5]]]

        def count(text):
            if text.startswith("reader"):
                return 3201 if text.count("x") > reader_limit else 100
            return 3201 if len(text.split("\n\n")) > capacity else 100

        with patch("replacement.render", side_effect=lambda e, ids: "reader"+"x"*len(ids)):
            return select(entries, pairs, [0, 1, 2], [3, 4], dict(ids=[0, 1, 4, 5]),
                          {4: 1, 5: score}, {0: -10, 1: 5, 2: 3}, question,
                          SimpleNamespace(count=count))

    def test_remove_whole_weakest_except_leader(self):
        rows, trace = self.run_policy()
        self.assertEqual(rows["guard"]["ids"], [0, 1, 4, 5])
        self.assertEqual(rows["append"]["ids"], [0, 1, 2, 3])
        self.assertEqual([d["action"] for d in trace if d["mode"] == "guard"], ["replace", "append"])

    def test_tie_protects_prior(self):
        rows, trace = self.run_policy(score=3)
        self.assertEqual(rows["guard"], rows["prior"])
        self.assertNotEqual(rows["one"], rows["prior"])
        self.assertTrue(any(d["action"] == "score_block" for d in trace))

    def test_preserve_query_coverage(self):
        rows, _ = self.run_policy(score=6, question="photography")
        self.assertEqual(rows["guard"]["ids"], [0, 2, 3, 5])

    def test_spare_capacity_does_not_require_score_win(self):
        rows, _ = self.run_policy(capacity=5)
        self.assertEqual(rows["guard"]["ids"], [0, 1, 2, 3, 5])
        self.assertEqual(rows["append"], rows["guard"])

    def test_reader_cap(self):
        rows, _ = self.run_policy(capacity=6, reader_limit=4)
        self.assertEqual(rows["append"], rows["prior"])
        self.assertEqual(rows["guard"]["ids"], [0, 1, 4, 5])

    def test_no_second_eviction(self):
        rows, trace = self.run_policy(score=7, question="photography")
        self.assertEqual(rows["one"]["ids"], [0, 2, 3, 5])
        self.assertEqual(trace[-1]["action"], "no_eviction")
