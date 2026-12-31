"""Offline tests of A11 enumeration, scoring and bounded search."""
import unittest
from test_multi_evidence import build
from experiments.evidence_selection.JointSelection import candidates,optimize,ARMS


class JointSelectionTest(unittest.TestCase):
    def test_unlock_first_choice(self):
        p = build(["garden","trip","tea","music","bloom","tulips"])
        opts = candidates(p,[3,4,5],3)
        self.assertEqual(len(opts),6)
        self.assertEqual(optimize(p,opts,3,"joint")["added"],(4,5))
        self.assertIn(3,optimize(p,opts,3,"locked")["added"])
        self.assertEqual(len(optimize(p,opts,3,"one")["added"]),1)

    def test_no_change(self):
        p = build(["garden","trip","tea","music"])
        self.assertEqual(optimize(p,candidates(p,[3],None),None,"joint")["added"],())

    def test_displacement_cost(self):
        p = build(["garden","trip","tea","music"],9)
        opts = [(0.4,(3,))]
        self.assertEqual(optimize(p,opts,None,"joint")["added"],())
        self.assertEqual(optimize(p,opts,None,"unpenalized")["added"],(3,))

    def test_shared_allowance(self):
        p = build(["garden","trip","tea","bloom"+" a"*397,"tulips"+" b"*396])
        self.assertEqual(len(candidates(p,[3,4],None)),2)

    def test_invalid_pool(self):
        p = build(["garden","trip","tea","music"])
        for pool in ([3,3],[0,3]):
            with self.assertRaises(AssertionError):
                candidates(p,pool,None)

    def test_stable_tie(self):
        p = build(["garden","trip","tea","music","cider"])
        opts = [(1,(4,)),(1,(3,))]
        self.assertEqual(optimize(p,opts,None,"joint")["added"],(4,))

    def test_pruning_matches_full_scan(self):
        for cap in (9,12,18):
            p = build(["garden","trip","tea","bloom","tulips","garden bloom","tea"],cap)
            opts = candidates(p,[3,4,5,6],6)
            for arm in ARMS:
                scores = [0.]
                for score,added in opts:
                    if (arm=="locked" and 6 not in added) or (arm=="one" and len(added)>1):
                        continue
                    row = p.try_pack(added)
                    if row is None:
                        continue
                    if arm!="unpenalized":
                        score -= sum(5/(5+j) for j in p.original if j not in row["ids"])
                    scores.append(score)
                self.assertAlmostEqual(optimize(p,opts,6,arm)["score"],max(scores),places=5)
