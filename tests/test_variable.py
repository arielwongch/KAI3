"""A7 replacement tests with a deterministic whitespace tokenizer."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from variable import propose


class Tokens:
    def count(self,text):
        return len(text.split())


def swap(texts,cap=3200,question="garden bloom tulips",original=None,candidates=None):
    pairs = [[SimpleNamespace(text="[id] user: "+s,metadata={"dialogue_id":i})]
             for i,s in enumerate(texts)]
    return propose(pairs,original or [0,1,2],candidates or [3],question,Tokens(),cap)


class VariableTest(unittest.TestCase):
    def test_large_swap(self):
        choices,_ = swap(["garden","trip","trip","garden tulips"+" soil"*500])
        self.assertEqual(choices["single400"][0]["ids"],[0,1,2])
        self.assertEqual(choices["single800"][0]["ids"],[0,1,2,3])

    def test_protect_rare_term(self):
        choices,_ = swap(["garden","old story","bloom","garden tulips"],11)
        self.assertEqual(choices["single800"][0]["ids"],[0,2,3])

    def test_no_room(self):
        choices,trace = swap(["garden","bloom","garden tulips"],6,original=[0,1],candidates=[2])
        self.assertEqual(trace[0]["reason"],"protected")
        self.assertEqual(choices["single800"][0]["ids"],[0,1])

    def test_skip_unlinked(self):
        choices,trace = swap(["garden","trip","trip","music","garden tulips"],candidates=[1,3,3,4])
        self.assertEqual(len(trace),2)
        self.assertEqual(choices["protected800"][1]["pair"],3)
        self.assertEqual(choices["single800"][1]["pair"],4)

    def test_chronology_and_minimal_tail(self):
        choices,_ = swap(["garden","garden tulips","trip","trip trip"],10,
                         original=[0,2,3],candidates=[1])
        self.assertEqual(choices["single800"][0],dict(ids=[0,1,2],tokens=10))

    def test_oversized(self):
        choices,trace = swap(["garden","trip","trip","garden tulips"+" soil"*800])
        self.assertEqual(trace[0]["reason"],"oversize")
        self.assertEqual(choices["protected800"][1]["reason"],"unchanged")

    def test_shortlist_bound(self):
        choices,trace = swap(["garden","trip","trip"]+["music"]*8+["garden tulips"],
                             candidates=list(range(3,12)))
        self.assertEqual(len(trace),8)
        self.assertEqual(choices["single800"][1]["reason"],"unchanged")
