"""A12 offline checks. Optional integration test uses pinned local weights."""
import os
import unittest
from test_multi_evidence import build
from experiments.ranking.LearnedRelevance import gains,rescore,a11
from experiments.ranking.EncodeCandidates import Encoder,windows


class LearnedTest(unittest.TestCase):
    def test_windows(self):
        chunks = list(windows(list(range(160)),100))
        self.assertEqual([len(x) for x in chunks],[100,100,88])
        self.assertEqual(chunks[0][-64:],chunks[1][:64])
        self.assertEqual(chunks[-1][-1],159)
        self.assertEqual(len(list(windows([1]*100,100))),1)

    def test_invalid_window(self):
        with self.assertRaises(ValueError):
            list(windows([1],64))

    def test_calibration(self):
        values,rank = gains({0:-1000,1:0,2:1000})
        self.assertLess(values[0],values[1])
        self.assertEqual(values[1],2)
        self.assertGreater(values[2],values[1])
        self.assertEqual(rank[2],4)

    def test_preserves_options(self):
        p = build(["garden","bloom","tea","soil","garden tea"])
        old = a11.candidates(p,[3,4],4)
        results = rescore(p,old,{3:4,4:-2})
        self.assertEqual(results["lexical"],old)
        maps = {m:{s:v for v,s in rows} for m,rows in results.items()}
        for s in maps["lexical"]:
            self.assertAlmostEqual(maps["hybrid"][s],(maps["lexical"][s]+maps["encoder"][s])/2)
            self.assertIn(s,maps["rank"])

    def test_no_relevant_candidates(self):
        p = build(["garden","tea","bloom","garden"])
        opts = rescore(p,a11.candidates(p,[3],3),{3:-10})
        self.assertEqual(a11.optimize(p,opts["encoder"],3,"joint")["added"],())

    def test_learned_can_override_lead(self):
        p = build(["garden","tea","bloom","soil","bloom"])
        opts = rescore(p,a11.candidates(p,[3,4],4),{3:10,4:-10})
        self.assertEqual(a11.optimize(p,opts["encoder"],4,"joint")["added"],(3,))

    @unittest.skipUnless(os.getenv("CHECK_LOCAL_ENCODER"),"Optional cached weight check")
    def test_reference_pair_encoding(self):
        enc = Encoder()
        q = "Where was the picnic?"
        docs = {1:"In the park.",2:"On Sunday they had a picnic by the lake."}
        actual,count = enc.score(q,docs)
        self.assertEqual(count,2)
        batch = enc.tokenizer([q]*2,list(docs.values()),padding=True,return_tensors="pt").to(enc.device)
        with enc.torch.inference_mode():
            expected = enc.model(**batch).logits.flatten().tolist()
        for k,v in zip(docs,expected):
            self.assertAlmostEqual(actual[k],v,places=4)
        scores,count = enc.score(q,{1:"picnic "*800})
        self.assertGreater(count,1)
        self.assertEqual(list(scores),[1])
