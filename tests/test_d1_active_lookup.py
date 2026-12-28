import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from types import SimpleNamespace
from unittest.mock import patch

import d1_active_lookup as active


class ActiveLookupTests(unittest.TestCase):
    def test_controller_requests_unseen_content_once(self):
        self.assertEqual(active.decide("Where did Alice visit York, York?", "Alice did visit"), ["york"])
        self.assertEqual(active.decide("Where did Alice visit?", "ALICE visit"), [])

    def test_duplicate_and_oversized_hits_backfill(self):
        cost = [3, 2, 10, 2, 2].__getitem__
        self.assertEqual(active.fill([0], [0, 2, 3, 3], [1, 4], cost, 6), [0, 3, 1])

    def trial(self, question, gold):
        pairs = [[SimpleNamespace(text="[id] "+s, metadata=dict(dialogue_id=str(n), timestamp=""))]
                 for n, s in enumerate(["Alice visits", "city centre", "York guide"])]
        job = ("test", pairs, [0, 1, 2], dict(ids=["0","1"], tokens=6),
               dict(question=question, evidence=gold, category=1), {}, None)
        # The packer reserves one separator token between pairs.
        with patch.object(active, "FIRST", 3), patch.object(active, "CAP", 7):
            return {r["mode"]:r for r in active.evaluate(job, SimpleNamespace(count=lambda s:len(s.split())))}

    def test_trigger_finds_evidence_without_displacing_prefix(self):
        rows = self.trial("Alice visits York", ["0", "2"])
        self.assertEqual(rows["single"]["complete"], 0)
        for mode in ("targeted","selective"):
            self.assertEqual(rows[mode]["complete"], 1)
            self.assertEqual(rows[mode]["calls"], 1)

    def test_no_trigger_keeps_original(self):
        rows = self.trial("Alice visits", ["0", "1"])
        self.assertEqual(rows["selective"]["calls"], 0)
        self.assertEqual(rows["targeted"]["changed"], 0)
        self.assertEqual(rows["always"]["calls"], 1)

    def test_labels_cannot_change_decision(self):
        first = self.trial("Alice visits York", ["0", "2"])
        second = self.trial("Alice visits York", ["1"])
        for mode in first:
            for field in ("calls", "tokens", "changed", "missing_terms"):
                self.assertEqual(first[mode][field], second[mode][field])
