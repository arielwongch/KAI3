"""A6 policy tests use no provider or benchmark files."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from adaptive import features,gate


def decide(question, texts, proposal=(0,2)):
    feats = {i:features([SimpleNamespace(text="[session | 2025] Mary Jane: "+s)])
             for i,s in enumerate(texts)}
    return gate(question,[0,1],list(proposal),feats)


class GateTest(unittest.TestCase):
    def test_new_question_term(self):
        self.assertEqual(decide("Which garden plants?",["garden","trip","garden plants"]),"term")

    def test_protect_unique_query_term(self):
        self.assertEqual(decide("Which garden plants bloom?",["garden","bloom","garden plants"]),"lost_term")

    def test_no_link(self):
        self.assertEqual(decide("Which garden plants?",["garden","trip","plants"]),"no_linked_gain")

    def test_date_requires_temporal_question(self):
        texts = ["garden","trip","garden in 2024"]
        self.assertEqual(decide("When was the garden planted?",texts),"date")
        self.assertEqual(decide("Which garden?",texts),"no_linked_gain")

    def test_new_name(self):
        self.assertEqual(decide("Which garden?",["garden","trip","garden at Hyde Park"]),"name")

    def test_ignore_headers(self):
        self.assertEqual(features([SimpleNamespace(text="[2024] Mary Jane: garden")]),
                         ({"garden"},set(),set()))

    def test_no_change(self):
        self.assertEqual(decide("Which garden?",["garden","trip"],(1,0)),"unchanged")
