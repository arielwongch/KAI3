import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from adaptive_slots import extend


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class ExpansionTests(unittest.TestCase):
    def simulate(self, incoming=200, count=len):
        entries = [entry(i, role) for i, role in enumerate(
            ("user", "assistant", "user", "user", "user", "assistant", "user"))]
        first = dict(ids=[0, 4, 6])
        base = dict(ids=[0, 1, 6], incoming=incoming, added=[0, 1], reader=100, tokens=90)
        return extend(entries, [[e] for e in entries], [6], list(range(6)),
                      {i: i for i in range(6)}, {}, first, base, SimpleNamespace(count=count))

    def test_restore_then_expand(self):
        rows, _ = self.simulate()
        self.assertEqual(rows["restore"]["ids"], [0, 1, 4, 6])
        self.assertEqual(rows["three"], rows["restore"])
        self.assertEqual(rows["four"]["ids"], [0, 1, 3, 4, 6])

    def test_incoming_boundary(self):
        rows, trace = self.simulate(790, lambda s: 9)
        self.assertEqual(rows["three"]["incoming"], 800)
        self.assertEqual(rows["four"], rows["three"])
        self.assertEqual(trace[-1]["reason"], "incoming_cap")

    def test_skip_expensive_restoration(self):
        rows, trace = self.simulate(790, lambda s: 10 if s.startswith("[4]") else 4)
        self.assertEqual(trace[0]["reason"], "incoming_cap")
        self.assertEqual(rows["restore"]["ids"], [0, 1, 6])
        self.assertEqual(rows["four"]["ids"], [0, 1, 2, 3, 6])

    def test_raw_limit(self):
        rows, trace = self.simulate(count=lambda s: 3201 if "\n\n" in s else 10)
        self.assertEqual(rows["four"]["ids"], [0, 1, 6])
        self.assertEqual({t["reason"] for t in trace}, {"raw_cap"})

    def test_reader_limit(self):
        from unittest.mock import patch
        with patch("adaptive_slots.render", return_value="a"*3201):
            rows, trace = self.simulate()
        self.assertEqual(rows["four"]["ids"], [0, 1, 6])
        self.assertEqual({t["reason"] for t in trace}, {"reader_cap"})

