"""A14 retrieval and packing regression tests without network or weights."""
import unittest
from test_multi_evidence import build
from experiments.ranking.GranularityIndex import interleave,grouped_order,Lexical
from experiments.ranking.GranularityEval import coverage,rerank


class GranularityTest(unittest.TestCase):
    def test_striping(self):
        self.assertEqual(interleave([[4,3,2],[4,1],[],[3,2,0]]),[4,3,1,2,0])

    def test_two_turns_map_to_one_pair(self):
        turns,sessions = grouped_order([1,0,3,2,4],[0,0,1,1,2],[10,10,11],[11,10],set())
        self.assertEqual(turns,[0,1,2])
        self.assertEqual(sessions,[2,0,1])

    def test_exclusion_before_session_expansion(self):
        turn,session = grouped_order([0,1,2,3,4],[0,0,1,2,3],[1,1,1,2],[1,2],{0})
        self.assertEqual(turn,[1,2,3])
        self.assertEqual(session,[1,3,2])

    def test_lexical_full_text(self):
        scores = Lexical(["garden "*200+" tulips","garden park"]).search("tulips")
        self.assertGreater(scores[0],scores[1])

    def test_discovered_vs_selected(self):
        pack = build(["tea","trip","park","bloom","garden"])
        result = coverage(pack.pairs,[3,4],{3,4},[4],pack)
        self.assertEqual(result,dict(discovered=2,pool_complete=1,fits=1,all_selected=0))

    def test_oversize(self):
        pack = build(["tea","trip","park","bloom "*800,"garden"])
        result = coverage(pack.pairs,[3,4],{3},[],pack)
        self.assertEqual(result["pool_complete"],1)
        self.assertEqual(result["fits"],0)

    def test_no_credit_for_covered_case(self):
        p = build(["tea","trip","park","garden"])
        self.assertFalse(any(coverage(p.pairs,[3],set(),[3],p).values()))

    def test_outside_scores_irrelevant(self):
        p = build(["tea","trip","park","garden","bloom"])
        self.assertEqual(rerank(p,[3],{4:100,3:-4},None),rerank(p,[3],{3:-4},None))
