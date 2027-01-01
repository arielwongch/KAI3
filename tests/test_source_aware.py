"""Offline A15 provenance and selector tests."""
import unittest
from test_multi_evidence import build
from experiments.retrieval.SourceAware import provenance,constraints,policies,a6


class SourceTest(unittest.TestCase):
    def setUp(self):
        self.origin = {3:("pair","turn","session"),4:("turn",),5:("pair","turn")}
        self.rank = {3:1,4:2,5:3}
        self.pack = build(["tea","chair","grass","garden","bloom","garden tulips"])
        self.features = {j:a6.features(self.pack.pairs[j]) for j in self.rank}

    def test_primary_follows_interleaving(self):
        pools = dict(pair=[3,5,7],turn=[5,3,6],session=[3,5,8],mixed=[3,5,7])
        origin = provenance(pools)
        self.assertEqual(origin[3],("pair","session","turn"))
        self.assertEqual(origin[5],("turn","pair","session"))
        self.assertEqual(origin[7],("pair",))

    def test_bad_interleave(self):
        with self.assertRaises(AssertionError):
            provenance(dict(pair=[3],turn=[4],session=[5],mixed=[4]))

    def test_options(self):
        result = policies([(3.,(3,4)),(2.,(3,5)),(1.,(4,))],self.origin,self.rank,
                          self.features,self.pack.query)
        self.assertEqual(result["combined"],[(4.,(3,4)),(1.,(4,))])
        self.assertIn((3.5,(3,5)),result["agreement"])
        self.assertNotIn((2.,(3,5)),result["source_only"])
        self.assertIn((2.,(3,5)),result["clue_only"])

    def test_independent_of_input_order(self):
        for added in ((3,4),(4,3)):
            self.assertEqual(constraints(added,self.origin,self.rank,self.features,self.pack.query),
                             (True,True))

    def test_repeat_is_not_a_clue(self):
        self.features[4] = self.features[3]
        self.assertEqual(constraints((3,4),self.origin,self.rank,self.features,self.pack.query),
                         (True,False))

    def test_date_is_a_clue(self):
        self.features[4] = ({"garden"},{"2026"},set())
        self.assertEqual(constraints((4,3),self.origin,self.rank,self.features,self.pack.query),
                         (True,True))
