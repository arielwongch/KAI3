import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from second_slot import contest, select


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class SecondSlotTests(unittest.TestCase):
    def setUp(self):
        self.entries = [entry(i, role) for i, role in enumerate(
            ("user", "assistant", "user", "assistant", "user"))]
        self.units = [[e] for e in self.entries]
        self.owner = {i: i//2 for i in range(4)}
        self.scores = {0: 3, 1: 2, 2: 2, 3: 4}

    def test_cross_pair_and_tie(self):
        args = self.units, self.owner, self.scores, {0, 2, 4}
        self.assertEqual(contest(*args, True), (0, 2, 1, "incumbent"))
        self.assertEqual(contest(*args, False), (0, 2, 3, "trial"))

    def test_no_user_or_reply(self):
        self.assertEqual(contest(self.units, self.owner, self.scores, {3}, False)[3], "no_user")
        self.assertEqual(contest(self.units, self.owner, {0: 3}, {0}, True)[3], "no_reply")

    def test_actual_packing_preserves_user_leader(self):
        pairs = [self.entries[:2], self.entries[2:4], self.entries[4:]]
        turns = {f"{i//2}.{i%2}": score for i, score in self.scores.items()}
        base = dict(ids=[0, 2, 4], evicted=0)
        for cost in (399, 400):
            tok = SimpleNamespace(count=lambda text: cost)
            rows, decisions = select(self.entries, pairs, [2], [0, 1], {}, turns, base, "hiking", tok)
            self.assertIs(rows["sibling"], base)
            if cost == 399:
                self.assertEqual(rows["pool_reply"]["ids"], [0, 3, 4])
                self.assertEqual(rows["pool_reply"]["incoming"], 800)
            else:
                self.assertIs(rows["pool_reply"], base)
                self.assertEqual(decisions["pool_reply"]["reason"], "incoming_cap")

    def test_same_pair_can_win(self):
        self.scores[1] = 5
        for sibling in (True, False):
            self.assertEqual(contest(self.units, self.owner, self.scores, {0, 2}, sibling),
                             (0, 2, 1, "trial"))
