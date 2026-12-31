import unittest
from unittest.mock import patch


from experiments.evaluation import AnswerReview as d


class ReviewTests(unittest.TestCase):
    def test_sample_is_balanced_disjoint_and_order_invariant(self):
        choices = {"B": [1, 2, 3, 4], "A": [1, 2, 3, 4]}
        left = list(d.draw(choices, {"A-2", "B-1"}))
        self.assertEqual(left, list(d.draw({"A": [4, 2, 3, 1], "B": choices["B"]}, {"B-1", "A-2"})))
        self.assertEqual(len(set(left)), 4)
        self.assertFalse({"B-1", "A-2"}.intersection(left))
        self.assertEqual([k[0] for k in left], list("AABB"))

    def test_insufficient_pool(self):
        with self.assertRaises(ValueError):
            list(d.draw({"A": [1, 2]}, {"A-1"}))

    def test_bad_binding_or_duplicate_label_rejected(self):
        for codes in [["b"], ["a", "a"], []]:
            with patch.object(d, "rows", return_value=[dict(code=k, label="full") for k in codes]):
                with self.assertRaises(ValueError):
                    d.ratings("grades.csv", {"a"}, d.GRADES)

    def test_evidence_visibility_is_specific_to_each_input(self):
        def assess(visible, label):
            return d.judge(dict(code="x", visible=visible),
                           {"x": dict(label=label)}, {"x": dict(label="supported", turns="a b")},
                           {"a", "b", "c"})["full_visible"]
        self.assertEqual(assess("a b", "full"), 1)
        self.assertEqual(assess("a", "full"), 0)
        self.assertEqual(assess("a b c", "partial"), 0)

    def test_unknown_evidence_rejected(self):
        with self.assertRaises(ValueError):
            d.judge(dict(code="x"), {}, {"x": dict(label="supported", turns="a")}, {"b"})

    def test_supplemental_turn_must_be_visible(self):
        row = dict(key="k", group="sample", code="a", grade="full", full_visible=0, mode="lookup")
        extra = {"a": dict(turns="D1:2", decision="supported")}
        with patch.object(d, "read", return_value={"ids": ["D1:1"]}):
            with self.assertRaises(ValueError):
                list(d.contextual([row], extra))

    def test_counts_separate_rare_transitions(self):
        records = [dict(key=group, group=group, mode=mode, grade=grade,
                        complete=0, support="unverified", full_visible=0)
                   for group, pair in [("changes", ("wrong", "full")), ("sample", ("full", "partial"))]
                   for mode, grade in zip(("small", "lookup"), pair)]
        rows = [r for r in d.totals(records) if r["mode"] == "lookup"]
        self.assertEqual([(r["group"], r["gains"], r["losses"]) for r in rows],
                         [("sample", 0, 1), ("changes", 1, 0)])
