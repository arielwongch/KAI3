"""A13 shortlist, joint scoring and orientation checks."""
import os
import unittest
from test_multi_evidence import build
from experiments.ranking.EncodeSets import ce,shortlist,split_lengths,paired_inputs,predict
from experiments.evidence_selection.SetSelection import objectives,a11


class FakeTokenizer:
    cls_token_id = 10
    sep_token_id = 11

    def encode(self,text,**kwargs):
        return [int(t) for t in text.split()]


class SetTest(unittest.TestCase):
    def test_force_without_expanding(self):
        pool = list(range(12))
        scores = {j:-j for j in pool}
        self.assertEqual(shortlist(pool,scores,11),list(range(7))+[11])
        self.assertEqual(shortlist(pool,scores,2),list(range(8)))

    def test_shortlist_ties(self):
        self.assertEqual(shortlist([2,1],{2:1,1:1},None),[2,1])

    def test_lend_unused_space(self):
        self.assertEqual(split_lengths(4,70,30),(4,26))
        self.assertEqual(split_lengths(90,5,30),(25,5))
        self.assertEqual(split_lengths(40,40,31),(15,16))

    def test_orientation_same_tokens(self):
        p,rows,n = paired_inputs(FakeTokenizer(),"5",{1:"1 "*600,2:"2 "*500},[(1,2)])
        self.assertEqual(n,1)
        self.assertEqual(len(rows[0][1]),512)
        self.assertEqual(rows[0][1][:p],rows[1][1][:p])
        self.assertEqual(sorted(rows[0][1]),sorted(rows[1][1]))
        self.assertEqual([s[p] for _,s in rows],[1,2])

    def test_matching_gain_profile(self):
        pack = build(["garden","tea","chair","garden","soil","rose"])
        opts = a11.candidates(pack,[3,4,5],None)
        joint = {f"{x},{y}":float(x-y) for x in range(3,6) for y in range(3,6) if x!=y}
        arms = objectives(pack,opts,{3:1,4:2,5:3},joint)
        self.assertEqual(sorted(x for x,_ in arms["mean"]),sorted(x for x,_ in arms["independent"]))
        self.assertNotEqual(arms["forward"],arms["reverse"])
        flipped = {k:-v for k,v in joint.items()}
        reverse = objectives(pack,opts,{3:1,4:2,5:3},flipped)
        self.assertEqual(arms["mean"],reverse["mean"])
        self.assertEqual(arms["direct"],reverse["direct"])

    def test_no_doubles(self):
        p = build(["garden","tea","chair","garden"])
        result = objectives(p,a11.candidates(p,[3],None),{3:1},{})
        self.assertEqual(result["independent"],result["mean"])
        self.assertEqual(result["absolute"],result["direct"])

    @unittest.skipUnless(os.getenv("CHECK_LOCAL_ENCODER"),"Optional local weights")
    def test_direct_inference(self):
        model = ce.Encoder()
        q = "Where did the event take place?"
        docs = {0:"It was a picnic.",1:"The picnic was near the lake."}
        p,inputs,clipped = paired_inputs(model.tokenizer,q,docs,[(0,1)])
        self.assertEqual(clipped,0)
        scores = predict(model,p,inputs)
        for x,y in ((0,1),(1,0)):
            joined = docs[x]+" "+model.tokenizer.sep_token+" "+docs[y]
            ref,_ = model.score(q,{0:joined})
            self.assertAlmostEqual(scores[f"{x},{y}"],ref[0],places=3)
