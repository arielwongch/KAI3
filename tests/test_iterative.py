"""Local regression cases for A5 retrieval."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from iterative import group, merge, search


class Iterative(unittest.TestCase):
    def setUp(self):
        self.entries = [SimpleNamespace(text="[id] "+s,metadata=dict(
            session=i//3,dialogue_id=i,timestamp=""))
            for i,s in enumerate(["clay","pottery","clay","cycling","cycling","clay"])]
        self.pairs = group(self.entries,"session")
        self.tok = SimpleNamespace(count=lambda s:len(s.split()))

    def test_boundaries(self):
        self.assertEqual([len(p) for p in self.pairs],[2,1,2,1])
        self.assertEqual(search(self.pairs,[1],"","neighbors","session"),[0])

    def test_expansion(self):
        self.assertEqual(search(self.pairs,[0,1],"art","lexical","session"),[])
        self.assertIn(3,search(self.pairs,[0,1],"art","feedback","session"))

    def test_replacement(self):
        result = merge(self.pairs,[2,0],[2,1,1,3],self.tok,11,6)
        self.assertEqual(result,dict(ids=[2,3,4,5],tokens=8))

    def test_oversized_fallback(self):
        result = merge(self.pairs,[2,1],[0],self.tok,6,2)
        self.assertEqual(result,dict(ids=[2,3,4],tokens=6))
