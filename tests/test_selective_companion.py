import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from selective_companion import candidate, decide, replace


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        speaker=role, session_index=0, timestamp="today", dialogue_id=i))


class SelectiveCompanionTests(unittest.TestCase):
    def setUp(self):
        self.units = [[entry(i, role)] for i, role in enumerate(("user", "assistant", "user"))]
        self.owner = {0: 1, 1: 1, 2: 2}

    def test_rank_both_and_require_selected_user(self):
        scores = {0: 3, 1: 4, 2: 2}
        self.assertEqual(candidate(self.units, self.owner, scores, {0, 2}), ((0, 1), "eligible"))
        self.assertEqual(candidate(self.units, self.owner, scores, {2})[1], "no_assistant")
        self.assertEqual(candidate(self.units, self.owner, scores, {1})[1], "no_selected_user")
        scores[1] = 1
        self.assertEqual(candidate(self.units, self.owner, scores, {0, 2})[1], "outside_top_two")

    def test_eviction_guard(self):
        base = dict(evicted=1)
        for count in (0, 1, 2):
            trial = dict(evicted=count)
            rows = decide(base, trial)
            self.assertIs(rows["unguarded"], trial)
            self.assertIs(rows["guarded"], base if count > 1 else trial)
        self.assertTrue(all(r is base for r in decide(base, None).values()))

    def test_replacement_and_incoming_limit(self):
        entries = [u[0] for u in self.units] + [entry(3, "user")]
        pairs = [entries[:2], entries[2:3], entries[3:]]
        base = dict(ids=[0, 2, 3], evicted=0)
        for cost in (399, 400):
            tok = SimpleNamespace(count=lambda text: cost)
            rows, reason = replace(entries, pairs, [2], [0, 1], {0: 1, 1: 1},
                                   {"0.0": 2, "0.1": 3}, base, "hiking", tok)
            if cost == 399:
                self.assertEqual(reason, "accepted")
                self.assertEqual(rows["guarded"]["ids"], [0, 1, 3])
                self.assertEqual(rows["guarded"]["incoming"], 800)
            else:
                self.assertEqual(reason, "incoming_cap")
                self.assertIs(rows["unguarded"], base)
