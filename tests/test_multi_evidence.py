"""A10 packing tests without models or network."""
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from multi_evidence import Pack,expand


class Tokens:
    def count(self,text):
        return len(text.split())


def build(texts,cap=3200):
    pairs = [[SimpleNamespace(text="[id] user: "+s,metadata={
        "session":i//3,"dialogue_id":i,"timestamp":""})] for i,s in enumerate(texts)]
    return Pack(pairs,[0,1,2],"garden bloom tulips",Tokens(),"session",cap)


class PackingTest(unittest.TestCase):
    def test_new_terms_over_order(self):
        p = build(["garden","trip","trip","garden","tea","garden tulips"])
        result = p.select([3,4,5],3)
        self.assertEqual(result["next"]["added"],(3,4))
        self.assertEqual(result["complement"]["added"],(3,5))

    def test_no_complement(self):
        p = build(["garden","trip","trip","garden","garden"])
        self.assertEqual(p.select([3,4],3)["complement"]["added"],(3,))

    def test_limit_is_shared(self):
        p = build(["garden","trip","trip","garden"+" a"*396,"bloom"+" b"*396])
        self.assertEqual(p.try_pack((3,4))["incoming"],800)
        p = build(["garden","trip","trip","garden"+" a"*397,"bloom"+" b"*396])
        self.assertIsNone(p.try_pack((3,4)))
        self.assertEqual(p.select([3,4],3)["next"]["added"],(3,))

    def test_protect_query_and_lead(self):
        p = build(["garden","trip","tulips","bloom","tea"],9)
        self.assertEqual(p.try_pack((3,))["ids"],[0,2,3])
        self.assertIsNone(p.try_pack((3,4)))

    def test_duplicate_and_existing(self):
        p = build(["garden","trip","trip","garden"])
        for invalid in ((3,3),(2,3),(3,0,1)):
            with self.assertRaises(ValueError):
                p.try_pack(invalid)

    def test_no_fit(self):
        p = build(["garden","trip","trip","garden"+" a"*800])
        self.assertEqual(p.select([3],3)["single"]["ids"],[0,1,2])

    def test_expand_short_neighbor_list(self):
        p = build(["garden","trip","trip","garden","bloom","tea"])
        old = {"lists":{"lexical":[4,3],"neighbors":[]}}
        self.assertEqual(set(expand(p.pairs,p.original,"garden bloom",old,"session")),{3,4})

    def test_distinct_session(self):
        p = build(["garden","trip","trip","garden bloom","tea","tea","garden bloom now"])
        self.assertEqual(p.select([3,6],3)["complement"]["added"],(3,6))
