"""Deterministic A9 tests. No benchmark data or model downloads."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from routing import route, spoken, unique_match


class RoutingTest(unittest.TestCase):
    def decide(self,q,docs=None,lexical=0,neighbors=1):
        return route(q,docs or {0:"tea",1:"water"},
                     dict(lexical=lexical,neighbors=neighbors,semantic=0))

    def test_unique_number(self):
        self.assertTrue(unique_match("Order 42?",{0:"order 42",1:"142"},0))
        self.assertFalse(unique_match("Order 42?",{0:"42",1:"42"},0))

    def test_quoted_anchor(self):
        result = self.decide('Who said "green tea"?',{0:"Green Tea",1:"tea"})
        self.assertEqual(result["adaptive"],("lexical","exact"))
        self.assertEqual(result["intent"],("neighbors","dialogue"))

    def test_date_and_name(self):
        for s in ("June 12","Central Park"):
            self.assertTrue(unique_match("At "+s+"?",{0:s.lower()},0))

    def test_intent(self):
        self.assertEqual(self.decide("How many books?")["adaptive"],("lexical","quantity_time"))
        self.assertEqual(self.decide("What did she suggest?")["adaptive"],("neighbors","dialogue"))

    def test_no_candidate(self):
        self.assertEqual(self.decide("When?",lexical=None)["adaptive"],("semantic","fallback"))
        self.assertEqual(self.decide("Reply?",neighbors=None)["adaptive"],("semantic","fallback"))

    def test_exclude_header(self):
        self.assertEqual(spoken([SimpleNamespace(text="[2025 | D1:3] Mary Jane: green tea")]),"green tea")
