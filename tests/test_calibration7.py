import tempfile
import unittest
from pathlib import Path

from experiments.evaluation import ReviewerHandoff as c


class Calibration7Tests(unittest.TestCase):
    def test_only_derived_comparison_may_change(self):
        blob = b'{"answers":[1],"comparison":1}'
        digest = c.sha256(blob).hexdigest()
        current = dict(answers=[1], comparison=2)
        self.assertEqual(c.original_export(blob, digest, current)["comparison"], 1)
        with self.assertRaises(ValueError):
            c.original_export(blob + b" ", digest, current)
        with self.assertRaises(ValueError):
            c.original_export(blob, digest, dict(current, answers=[0]))

    def test_overlap_and_nonprimary_dispute(self):
        kind = "single-session-preference"
        grades = dict(single=0, whole=1, first=1)
        self.assertEqual(c.select(kind, grades), ["loss", "preference"])
        grades["whole"] = 0
        self.assertEqual(c.select(kind, grades), ["preference"])
        self.assertEqual(c.select("multi-session", grades), [])
        grades["single"] = 1
        self.assertEqual(c.select("multi-session", grades), ["gain"])

    def test_context_and_date_binding(self):
        case = dict(question_id="a", question="when", question_date="Monday")
        code = c.identity({}, case, "one")
        self.assertNotEqual(code, c.identity({}, case, "two"))
        case["question_date"] = "Tuesday"
        self.assertNotEqual(code, c.identity({}, case, "one"))

    def test_exclusive_and_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "packet"
            files = {"reviewer/packet.json": {"cases": [1]}}
            c.handoff(files, True, output)
            c.handoff(files, False, output)
            with self.assertRaises(FileExistsError):
                c.handoff(files, True, output)
            files["reviewer/packet.json"]["cases"].clear()
            with self.assertRaises(ValueError):
                c.handoff(files, False, output)
