import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from types import SimpleNamespace
from unittest.mock import patch
from message_ranking import evaluate, hits, rankings, ranks


class MessageRankingTests(unittest.TestCase):
    def test_maximum_keeps_negative_scores_and_singletons(self):
        scores = rankings([0, 1], [["a", "b"], ["c"]], {0: -4, 1: -2},
                          {"0.0": -3, "0.1": -1})
        self.assertEqual(scores["maximum"], {0: -1, 1: -2})
        self.assertEqual(scores["pair"], {0: -4, 1: -2})

    def test_fusion_uses_ranks_and_stable_pool_order(self):
        scores = rankings([1, 0], [["a", "b"], ["c", "d"]], {0: 200, 1: -20},
                          {"0.0": 1, "0.1": 2, "1.0": 3, "1.1": 4})
        self.assertAlmostEqual(scores["fusion"][1], 1/61 + 1/62)
        self.assertEqual(ranks([1, 0], scores["fusion"]), {1: 1, 0: 2})

    def test_clue_cutoffs_and_unavailable_messages(self):
        owner = {"a": 8, "b": 8, "c": 3}
        order = {8: 2, 3: 5}
        self.assertEqual(hits(set("abcd"), order, owner, 2), 2)
        self.assertEqual(hits(set("abcd"), order, owner, 5), 3)

    def test_missing_score_fails(self):
        with self.assertRaises(KeyError):
            rankings([0], [["a", "b"]], {0: 2}, {"0.0": 0})
    def test_trace_separates_pair_index_from_rank(self):
        entries = [SimpleNamespace(metadata={"dialogue_id": "clue"})]
        pack = SimpleNamespace(base={"ids": []})
        row = dict(ids=["clue"], added=[0], tokens=1, incoming=1)
        data = dict(pair=dict(scores={0: 1}, seconds=1), turn=dict(scores={}, seconds=0),
                    device="cpu")
        case = dict(question_id="q", question_type="example")
        with patch("message_ranking.a14.rerank", return_value=row), \
             patch("message_ranking.a5.marked_ids", return_value={"clue"}), \
             patch("message_ranking.render", return_value="text"):
            rows, trace, _ = evaluate(case, entries, [entries], [0], dict(overlap=pack, single=pack),
                                      data, SimpleNamespace(count=lambda s: 1))
        self.assertEqual(len(rows), 6)
        self.assertEqual(trace[0]["pair_index"], 0)
        self.assertEqual(trace[0]["pair"], 1)

