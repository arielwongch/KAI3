import unittest

from experiments.evaluation import SourceReview as audit


class SourceTests(unittest.TestCase):
    def test_comparison_preserves_disagreement_and_checks_identity(self):
        r = dict(key="q", mode="small", grade="full", group="sample",
                 answer_code="a", source_code="x")
        old = dict(key="q", mode="small", group="sample", code="a", context="unverified")
        labels = {"x": dict(decision="supported")}
        result = audit.compare_full([r], labels, [old])
        self.assertEqual(result[0]["changed"], 1)
        with self.assertRaises(ValueError):
            audit.compare_full([r], labels, [dict(old, code="b")])

    def setUp(self):
        self.entries = dict(audit.render(dict(session_1_date_time="June 8", session_1=[
            dict(speaker="Lee", text="Here", dia_id="a", blip_caption="snake"),
            dict(speaker="Jo", text="There", dia_id="b")])))
        self.row = dict(source_code="x", decision="supported", turns="a", reason="Named")
        self.ids = {"x": {"a"}}

    def response(self, ident):
        return dict(ids=[ident], answer="same", input_hash=audit.d.tag([{}, "Q", self.entries[ident]]))

    def test_caption_and_binding(self):
        r = self.response("a")
        self.assertIn("Image caption: snake", self.entries["a"])
        self.entries["a"] = self.entries["a"].splitlines()[0]
        with self.assertRaises(ValueError):
            audit.bind({}, "Q", self.entries, r)

    def test_answer_identity_does_not_imply_same_support(self):
        (a, one), (b, two) = [audit.bind({}, "Q", self.entries, self.response(i)) for i in "ab"]
        self.assertNotEqual(a, b)
        self.assertEqual(one["answer"], two["answer"])
        self.assertEqual(set(one), {"answer", "question", "context"})

    def test_reject_invisible_or_missing_citation(self):
        for turns in ["a b", ""]:
            with self.assertRaises(ValueError):
                audit.validate([dict(self.row, turns=turns)], self.ids)

    def test_exact_coverage(self):
        for rows in [[], [self.row, self.row], [dict(self.row, source_code="oops")]]:
            with self.assertRaises(ValueError):
                audit.validate(rows, self.ids)
        self.assertEqual(audit.validate([self.row], self.ids)["x"], self.row)

    def test_unverified_without_matching_turn(self):
        audit.validate([dict(self.row, decision="unverified", turns="")], self.ids)
