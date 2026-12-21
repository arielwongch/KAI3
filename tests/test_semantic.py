"""A8 deterministic unit tests, no model download."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from semantic import fusion,orders,semantic_scores


class Fake:
    def chunks(self,text):
        return text.split("|")

    def embed(self,texts):
        return [[2,0] if s=="match" else [0,1] for s in texts]


class RerankTests(unittest.TestCase):
    def test_overlap(self):
        self.assertEqual(fusion([[1,2,3],[4,3]]),[3,1,4,2])

    def test_duplicate_within_source(self):
        self.assertEqual(fusion([[1,2,2,2],[3]]),[1,3,2])

    def test_max_chunk(self):
        scores = semantic_scores(Fake(),"match",{5:"other|match",6:"other"})
        self.assertEqual(scores,{5:1.,6:0.})

    def test_membership_control(self):
        sources = dict(lexical=list(range(8)),neighbors=list(range(8,16)))
        result = orders(sources,{i:float(i) for i in range(16)})
        self.assertEqual(set(result["semantic8"]),set(result["rrf"]))
        self.assertNotIn(15,result["semantic8"])
        self.assertEqual(result["semantic"],list(reversed(range(8,16))))

    def test_stable_ties(self):
        result = orders(dict(lexical=[7,2],neighbors=[3]),{7:1.,2:1.,3:1.})
        self.assertEqual(result["semantic"],[7,3,2])

    def test_empty_sources(self):
        result = orders(dict(lexical=[],neighbors=[]),{})
        self.assertTrue(all(not v for v in result.values()))
