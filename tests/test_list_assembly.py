import unittest

from experiments.reader.DraftCitations import measure
from experiments.reader.ListAssembly import MODES, notes, summarize


class ListAssemblyTests(unittest.TestCase):
    def test_only_in_range_sources(self):
        self.assertEqual(notes("0|A\n2 | B\n3|C\n1|  \n1. D", 2), ["2|B"])

    def test_copied_example_is_not_necessarily_supported(self):
        metrics = measure(["3|apples", "1|red"], [{"text": "Red"}] * 3, "red, blue")
        self.assertEqual(metrics, dict(notes=2, copied=1, literal=1, covered=1, required=2))

    def test_shared_answers_and_paired_losses(self):
        cases = [dict(mode=m, kind="list", history="A", code="x" if m=="draft" else "y",
                      tokens=2, clipped=0, final_clipped=False) for m in MODES]
        packet = [dict(choices={"x":"red", "y":"red, blue"}, reference="red, blue")]
        grades = [dict(code="x", grade="fail", missing=1, stale=0, other=0),
                  dict(code="y", grade="full", missing=0, stale=0, other=0)]
        draft = summarize(cases, packet, grades)[2]
        self.assertEqual(draft["paired"]["neutral"], dict(gains=0, losses=1))
        grades[0]["missing"] = 0
        with self.assertRaises(ValueError):
            summarize(cases, packet, grades)

    def test_unknown_has_no_required_items(self):
        packet = [dict(choices={"x":"red"}, reference="unknown")]
        with self.assertRaises(ValueError):
            summarize([], packet, [dict(code="x", grade="fail", missing=1, stale=0, other=0)])
