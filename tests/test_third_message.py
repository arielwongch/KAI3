import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from third_message import priority, select


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class ThirdMessageTests(unittest.TestCase):
    def test_gate(self):
        self.assertIsNone(priority("gate", 1, 1, 0, True))
        self.assertIsNone(priority("both_gate", 1, 3, 0, False))
        self.assertEqual(priority("gate", 1, 2, 0, True), -1)
        self.assertEqual(priority("gate", 2, 1, 1, False), -2)

    def test_independent_bonuses(self):
        self.assertEqual(priority("terms", 4, 3, 3, True), 0)
        self.assertEqual(priority("sessions", 4, 3, 3, True), -2.5)
        self.assertEqual(priority("sessions", 4, 0, 0, True), -4)
        self.assertEqual(priority("both", 4, 3, 3, True), 1.5)

    def simulate(self, incoming=200, kept=(0, 1, 4), count=len):
        entries = [entry(i, role) for i, role in enumerate(
            ("user", "assistant", "user", "user", "user"))]
        entries[3].metadata["session_index"] = 1
        entries[3].text += " camping"
        restored = dict(ids=list(kept), incoming=incoming, tokens=100, reader=90)
        return select(entries, [[e] for e in entries], [4], list(range(4)),
                      {0: 5, 1: 6, 2: 4, 3: 3}, {}, restored, restored,
                      "hiking camping", SimpleNamespace(count=count))

    def test_session_and_term_change_winner(self):
        rows, trace = self.simulate()
        self.assertEqual([d["position"] for d in trace], [2, 3])
        for row in rows.values():
            self.assertEqual(row["ids"], [0, 1, 3, 4])

    def test_restoration_cannot_be_replaced(self):
        rows, trace = self.simulate(kept=(0, 1, 2, 4))
        self.assertEqual(trace, [])
        self.assertTrue(all(r["ids"] == [0, 1, 2, 4] for r in rows.values()))

    def test_budget_and_abstention(self):
        rows, trace = self.simulate(790, count=lambda s: 10 if "camping" in s else 9)
        self.assertEqual(trace[-1]["reason"], "incoming_cap")
        self.assertEqual(rows["both"]["incoming"], 800)
        self.assertEqual(rows["both_gate"]["ids"], [0, 1, 4])

    def test_context_limit(self):
        rows, trace = self.simulate(count=lambda s: 3201 if "\n\n" in s else 9)
        self.assertEqual({d["reason"] for d in trace}, {"raw_cap"})
        self.assertTrue(all(r["ids"] == [0, 1, 4] for r in rows.values()))

