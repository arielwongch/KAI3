import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from joint_replacement import select
from joint_replacement_audit import compare
from unittest.mock import patch


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class JointReplacementTests(unittest.TestCase):
    def run_policy(self, score=4, capacity=4, question="hiking", reader_limit=10):
        entries = [entry(i, "user") for i in range(6)]
        entries[2].text += " photography"
        pairs = [[entries[0]], [entries[1]], entries[2:4], [entries[4]], [entries[5]]]

        def count(text):
            if text.startswith("reader"):
                return 3201 if text.count("x") > reader_limit else 100
            return 3201 if len(text.split("\n\n")) > capacity else 100

        with patch("joint_replacement.render", side_effect=lambda e, ids: "reader"+"x"*len(ids)):
            return select(entries, pairs, [0, 1, 2], [3, 4], dict(ids=[0, 1, 4, 5]),
                          {4: 1, 5: score}, {0: -10, 1: 5, 2: 3}, question,
                          SimpleNamespace(count=count))

    def test_all_feasible_sets(self):
        rows, options = self.run_policy(capacity=6)
        self.assertEqual(len(options), 10)
        self.assertTrue(all(0 in o["ids"] and ((2 in o["ids"]) == (3 in o["ids"])) for o in options))
        for row in rows.values():
            self.assertEqual(row["ids"], list(range(6)))

    def test_joint_gain_can_pay_for_a_pair(self):
        rows, _ = self.run_policy(score=2)
        self.assertEqual(rows["gain"]["ids"], [0, 1, 4, 5])
        self.assertGreater(rows["gain"]["net"], 0)

    def test_negative_net_can_abstain(self):
        rows, _ = self.run_policy(score=-10)
        self.assertEqual(rows["count"]["ids"], [0, 1, 4, 5])
        self.assertEqual(rows["gain"]["ids"], [0, 1, 2, 3])

    def test_coverage_and_score_tie(self):
        rows, options = self.run_policy(score=5, question="photography")
        self.assertTrue(all(2 in o["ids"] for o in options))
        self.assertEqual(rows["count"]["ids"], [0, 2, 3, 5])
        self.assertIsNone(rows["gain"]["victim"])

    def test_raw_and_reader_limit_agree(self):
        _, raw = self.run_policy(capacity=4)
        _, reader = self.run_policy(capacity=6, reader_limit=4)
        self.assertEqual(raw, reader)
        self.assertEqual(len(raw), 6)

    def test_reference_is_not_hardcoded(self):
        rows = [dict(key=1, mode=m, complete=v, found=v, evicted=0,
                     reader=100, incoming=50, context=m)
                for m,v in (("guard", 1), ("three", 0), ("gain", 0))]
        summary, changes = compare(rows, "guard", "gain")
        self.assertEqual(summary["losses"], 1)
        self.assertEqual(changes[0]["marks_delta"], -1)
