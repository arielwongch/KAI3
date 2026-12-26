import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from conditional_reply import route, MODES


class ConditionalReplyTests(unittest.TestCase):
    def run_case(self, question, reply):
        ranked = [(i, "user", 5-i) for i in range(4)]
        if reply is not None:
            ranked.append((5, "assistant", reply))
        choices, _ = route(question, ranked[::-1])
        self.assertEqual(tuple(choices), MODES)
        self.assertFalse(choices["user"])
        self.assertTrue(choices["mixed"])
        return choices

    def test_explicit_reference(self):
        result = self.run_case("What did you suggest for dinner?", -3)
        self.assertTrue(result["wording"] and result["conditional"])
        self.assertFalse(result["score"])

    def test_ambiguous_output_requires_competitive_reply(self):
        question = "Which suggestions were about hiking?"
        self.assertFalse(self.run_case(question, 3)["conditional"])
        self.assertTrue(self.run_case("Which suggestions were about hiking?", 4)["conditional"])

    def test_recall_requires_stronger_evidence(self):
        question = "Remind me of the destination."
        self.assertFalse(self.run_case(question, 5)["conditional"])
        self.assertTrue(self.run_case(question, 6)["conditional"])

    def test_personal_fact_without_cue(self):
        result = self.run_case("When was my first class?", 10)
        self.assertTrue(result["score"])
        self.assertFalse(result["conditional"])

    def test_no_reply(self):
        self.assertFalse(self.run_case("Can you recall my birthday?", None)["conditional"])

    def test_short_pool(self):
        choices, _ = route("Can you summarize?", [(0, "assistant", 0)])
        self.assertTrue(choices["score"])
