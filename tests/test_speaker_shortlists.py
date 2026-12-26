import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from speaker_shortlists import rank, shortlist
from speaker_shortlist_audit import stage


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class SpeakerShortlistTests(unittest.TestCase):
    def test_high_scoring_users(self):
        rows = [(i, "user" if i < 9 else "assistant", -i) for i in range(12)]
        self.assertEqual(list(shortlist(rows, "user")), list(range(8)))
        self.assertEqual(list(shortlist(rows, "mixed")), list(range(8)))
        self.assertEqual(list(shortlist(rows, "reserved")), [0, 1, 2, 3, 4, 5, 9, 10])

    def test_high_scoring_replies(self):
        rows = [(i, "assistant" if i < 8 else "user", -i) for i in range(16)]
        self.assertEqual(list(shortlist(rows, "mixed")), list(range(8)))
        self.assertEqual(set(shortlist(rows, "reserved")), {0, 1, 8, 9, 10, 11, 12, 13})

    def test_backfill(self):
        for role in ("user", "assistant"):
            rows = [(i, role, -i) for i in range(9)]
            self.assertEqual(list(shortlist(rows, "reserved")), list(range(8)))

    def test_scores_and_ties(self):
        pairs = [[entry(0, "user"), entry(1, "assistant")], [entry(2, "user")]]
        result = rank(pairs, [1, 0], {1: 3, 0: 10}, {"0.0":2, "0.1":3})
        self.assertEqual([i for i, _, _ in result], [2, 1, 0])
        self.assertEqual(rank(pairs, [0], {}, {"0.0":2, "0.1":3})[0][0], 1)

    def test_first_failure_stage(self):
        self.assertEqual(stage(False, False, False), "pool")
        self.assertEqual(stage(True, False, False), "shortlist")
        self.assertEqual(stage(True, True, False), "packing")
        self.assertEqual(stage(True, True, True), "recovered")

    def test_unknown_policy(self):
        with self.assertRaises(ValueError):
            shortlist([], "other")
