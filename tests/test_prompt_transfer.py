import unittest
from copy import deepcopy

from experiments.reader import PromptTransfer as transfer


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.story = dict(id="place", turns=[dict(date="2026-01-01",speaker="A",text="Meet in Bath.")],
                          questions=[dict(kind=k, question=k, reference="Bath", evidence=[1])
                                     for k in ("single","list")])

    def test_excludes_prior_history(self):
        with self.assertRaises(ValueError):
            transfer.validate([self.story], {"meet in bath."})
        with self.assertRaises(ValueError):
            transfer.validate([self.story, deepcopy(self.story)], set())

    def test_rejects_invalid_evidence(self):
        self.story["questions"][0]["evidence"] = [2]
        with self.assertRaises(ValueError):
            transfer.validate([self.story], set())

    def test_dialogue_does_not_include_annotations(self):
        self.assertEqual(transfer.render(self.story["turns"]), "[2026-01-01] A: Meet in Bath.")

    def test_rejects_unordered_history(self):
        self.story["turns"].append(dict(date="2025-12-01",speaker="B",text="Before"))
        with self.assertRaises(ValueError):
            transfer.render(self.story["turns"])

    def test_pair_by_history_and_kind(self):
        cases = [dict(history="A",kind=kind,mode=m,tokens=10,output=1,clipped=0,
                      grade="full" if (kind=="single") == (m=="neutral") else "partial")
                 for kind in ("single","list") for m in transfer.MODES]
        overall, single, multi = transfer.summarize(list(reversed(cases)))
        self.assertEqual((overall["gains"],overall["losses"]),(1,1))
        self.assertEqual((single["delta"],multi["delta"]),(1,-1))
        self.assertEqual((overall["low"],overall["high"]),(0,0))
