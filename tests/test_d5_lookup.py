import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from types import SimpleNamespace
from unittest.mock import patch

from d5_lookup import lookup, d1
from d5_packet import sample
from d5_audit import assess, interval


class D5Tests(unittest.TestCase):
    def trial(self, question, candidate="York gallery"):
        pairs = [[SimpleNamespace(text="[id] " + content, metadata=dict(
            dialogue_id=j, timestamp=""))] for j,content in enumerate(["Ana visits","dull day", candidate])]
        with patch.object(d1,"FIRST",3), patch.object(d1,"CAP",7):
            return lookup(pairs,[0,1,2],dict(ids=[0,1]),question, SimpleNamespace(count=lambda s:len(s.split())))

    def test_lookup_changes_new_evidence(self):
        r = self.trial("Ana visits York")
        self.assertTrue(r["request"])
        self.assertEqual(r["ids"], [0,2])
        self.assertEqual(r["first"],3)
        self.assertLessEqual(r["tokens"],7)

    def test_large_hit_backfills_without_eviction(self):
        self.assertEqual(self.trial("York", "York " * 30)["ids"], [0,1])

    def test_rule_does_not_request_present_terms(self):
        self.assertFalse(self.trial("Ana visits")["request"])

    def test_blind_draw_is_unique_deterministic_and_has_priority(self):
        choices = {1:4, 3:2, 5:4}
        first, second = sample(choices)
        self.assertEqual(first,3)
        self.assertNotEqual(first,second)
        self.assertEqual(sample(dict(reversed(list(choices.items())))),(first,second))

    def test_exact_match_can_miss_correct_phrase(self):
        r = assess(dict(answer="Paris",category=4,evidence=["d1"]),
                   dict(answer="Ana visited Paris.",ids=["d1"],tokens=4,
                        stop="stop",prompt=14,output=6,ms=10))
        self.assertEqual((r["exact"],r["phrase"],r["complete"],r["reader_tokens"]),(0,1,1,20))

    def test_bootstrap_of_constant_gaps(self):
        self.assertEqual(interval([0.5]*10),(0.5,0.5))
