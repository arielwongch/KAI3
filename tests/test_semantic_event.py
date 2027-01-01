import csv
import unittest
from types import SimpleNamespace

from experiments.packing import SemanticEvent as event


class Encoder:
    def embed(self, texts):
        self.texts = texts
        return [[1, 0], [0, 1], [1, 0]]


class SemanticEventTests(unittest.TestCase):
    def choose(self, question, reply="I ran a fundraiser.", previous="Yesterday?"):
        pairs = [[SimpleNamespace(text=f"[June] {name}: {msg}", metadata=dict(speaker=name))]
                 for name, msg in (("Anna", previous), ("Robin", reply))]
        self.encoder = Encoder()
        return dict(event.decisions(question, pairs, {0: ("a", "b", True)}, self.encoder))

    def test_semantic_reply_without_shared_word(self):
        row = self.choose("When did Anna host the benefit?",
                          "Robin ran a fundraiser.\nImage caption: benefit")[0]
        self.assertEqual(self.encoder.texts[-1], "ran a fundraiser.")
        self.assertNotIn("Anna", self.encoder.texts[0])
        self.assertEqual((row["overlap"], row["semantic_tense"]), (0, 1))

    def test_future_only_vetoes_past_question(self):
        for aux, veto in (("did", 1), ("will", 0)):
            row = self.choose(f"When {aux} Anna host the benefit?", "I hope to host a benefit.")[0]
            self.assertEqual(row["veto"], veto)
            for arm in ("semantic", "overlap"):
                self.assertEqual(row[arm], 1)
                self.assertEqual(row[arm+"_tense"], 1-veto)

    def test_original_time_and_stage_gates(self):
        self.assertFalse(self.choose("Did Anna host a benefit?"))
        self.assertFalse(self.choose("What did Anna do as a child?"))
        self.assertTrue(self.choose("What did Anna do as a child?", previous="Growing up?"))

    def test_archived_deltas_and_budgets(self):
        with (event.DEST/"cases.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 400)
        self.assertEqual(len({(r["key"], r["arm"]) for r in rows}), 400)
        for key in {r["key"] for r in rows}:
            group = {r["arm"]: r for r in rows if r["key"] == key}
            self.assertEqual(set(group), {"fixed", *event.ARMS})
            self.assertEqual(len({r["ranking_hash"] for r in group.values()}), 1)
            for row in group.values():
                self.assertTrue(0 < int(row["tokens"]) <= event.q.CAP)
                self.assertLessEqual(len(row["promoted"].split()), 2)
                for ref in ("fixed", "overlap"):
                    prefix = "vs_"+ref+"_"
                    self.assertEqual(int(row["found"])-int(group[ref]["found"]),
                                     len(row[prefix+"added_marked"].split()) -
                                     len(row[prefix+"lost_marked"].split()))
