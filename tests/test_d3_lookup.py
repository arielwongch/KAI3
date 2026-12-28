import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from types import SimpleNamespace
from d3_inputs import features, visible_turns
from d3_budget import matched_random
from d3_lookup import grade, summarize, training


class LookupTest(unittest.TestCase):
    def test_random_call_budget(self):
        # Two of the six size-two subsets gain one correct answer.
        self.assertEqual(matched_random([1, -1, 0, 0], 2, 1), (0, 1/3))
        self.assertEqual(matched_random([1, 1, -1], 3, 1), (1, 1))

    def test_heldout_conversation_never_trains_on_itself(self):
        rows = [dict(dataset=d, group=g, required=n)
                for d,g,n in [("LoCoMo","a",1), ("LoCoMo","b",1), ("LoCoMo","b",0),
                              ("LoCoMo-C2","b",1), ("C3","",2), ("LongMemEval","",1)]]
        self.assertEqual(training(rows, "a"), rows[1:2])
        self.assertEqual(training(rows, ""), rows[:2])

    def test_visible_page_preserves_turns_and_chronology(self):
        pairs = [[SimpleNamespace(text=text, metadata={"dialogue_id":i})]
                 for i,text in enumerate(["unseen", "one\n\ntwo", "three", "four"])]
        turns = visible_turns("one\n\ntwo\n\nthree", pairs, [0,1,2], [2,3,1,0])
        self.assertEqual(turns, ["one\n\ntwo", "three"])

    def test_features_count_turns_not_duplicates(self):
        result = features("Where did Alice visit York?", ["[m] Alice Alice visit", "[n] Visit Paris"])
        self.assertAlmostEqual(result["best"], 2/3)
        self.assertAlmostEqual(result["missing"], 1/3)
        self.assertAlmostEqual(result["repeated"], 1/3)
        self.assertEqual(features("", [])["density"], 0)

    def row(self, first, single, always, required=1):
        return dict(dataset="test", key="i", required=required, first=first, single=single,
                    always=always, rule=0, search_ms=1.2)

    def test_gate_uses_threshold_and_preserves_harm(self):
        for p, expected in [(0.5, 1), (0.499, 0)]:
            result = list(grade(self.row(0,1,0), p, 0.25))[-1]
            self.assertEqual(result["harm"], expected)
            self.assertEqual(result["call"], expected)
            self.assertEqual(result["decision_ms"], 0.25)

    def test_unannotated_costs_and_gap_without_gain(self):
        data = [self.row(0,0,1), self.row(0,1,1), self.row(0,0,0,0), self.row(1,1,1)]
        rows = [r for raw in data for r in grade(raw, 0.7, 1.0)]
        result = list(summarize(rows))[-1]
        self.assertEqual((result["annotated"], result["calls"]), (3,4))
        self.assertEqual((result["detected"], result["false_alarms"]), (2,1))
        self.assertEqual((result["wins"], result["losses"]), (1,0))
