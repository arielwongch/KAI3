import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from independent_transfer import select
from independent_audit import compare
from targeted_recovery import promote
from sgd_recall import target, history


def example(key, prefix):
    ids = [prefix + str(n) for n in (1, 2)]
    return dict(question_id=key, question=key, question_type="multi-session",
                answer_session_ids=ids, haystack_session_ids=ids,
                haystack_sessions=[[dict(role="user", content=s)] for s in ids])


def turn(speaker, text, act, slot, value):
    return dict(speaker=speaker, utterance=text, frames=[
        dict(service="Hotels_4", actions=[dict(act=act, slot=slot, values=[value])])])


class IndependentTests(unittest.TestCase):
    def test_filter_used_and_duplicate_content(self):
        old = example("old", "used")
        duplicate = example("newid", "other")
        duplicate["haystack_sessions"] = old["haystack_sessions"]
        examples = [old, duplicate, example("old_abs", "fresh"), example("new", "novel")]
        self.assertEqual(select(examples, ["old_abs"], 1), ["new"])
        with self.assertRaises(ValueError):
            select(examples, ["old_abs"], 2)

    def test_reproducible_order(self):
        examples = [example(k, k) for k in "abcd"]
        self.assertEqual(select(examples, [], 3), select(examples[::-1], [], 3))

    def test_address_link_and_mark(self):
        d = dict(dialogue_id="sample", turns=[
            turn("USER", "Find a hotel", "REQUEST", "place_name", ""),
            turn("SYSTEM", "Try Hotel North", "OFFER", "place_name", "Hotel North"),
            turn("USER", "Where is it?", "REQUEST", "street_address", ""),
            turn("SYSTEM", "At 12 River Lane", "INFORM", "street_address", "12 River Lane")])
        self.assertEqual(target(d, "Hotels_4"), (1, 3, "Hotel North", "12 River Lane"))
        case = history("key", [d], "sample", 3, "What address?")
        self.assertEqual([m["has_answer"] for m in case["haystack_sessions"][0]],
                         [False, False, False, True])
        d["turns"][0]["utterance"] = "I know 12 River Lane"
        self.assertIsNone(target(d, "Hotels_4"))

    def test_paired_results(self):
        rows = [dict(key=i, mode=mode, complete=hit, context=hit)
                for mode, hits in (("guarded", [1, 0, 1]), ("control", [0, 1, 1]))
                for i, hit in enumerate(hits)]
        self.assertEqual(compare(rows, "control"),
                         dict(against="control", wins=1, losses=1, ties=1, changed=2))
    def test_targeted_removal_keeps_all_other_ranks(self):
        original = [3, 9, 2, 8]
        self.assertEqual(promote(original, 2), [2, 3, 9, 8])
        self.assertEqual(original, [3, 9, 2, 8])
        with self.assertRaises(ValueError):
            promote(original, 7)
        with self.assertRaises(ValueError):
            promote([1, 2, 1], 1)
