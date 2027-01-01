import unittest

from experiments.reader import PromptFactors as prompts
from experiments.evaluation.PromptReview import changes, cited_ids


class FactorTests(unittest.TestCase):
    def test_crossed_instructions(self):
        for with_check, without in (("check", "neutral"), ("both", "value")):
            self.assertEqual(prompts.PROMPTS[with_check].replace(prompts.CHECK+"\n",""),
                             prompts.PROMPTS[without])
        self.assertEqual(prompts.PROMPTS["both"], prompts.SYSTEM)

    def test_question_exclusions(self):
        data = {"id": {"qa": [dict(question=q, category=2, answer="yes", evidence=["D1:1"])
                             for q in ["Old", "old ", "Other", "New", "Fresh"]]}}
        self.assertEqual(set(prompts.choose(data, {"id":[0]}, {"other"})["id"]), {3,4})

    def test_only_prompt_changes(self):
        observed = []
        def capture(endpoint, payload):
            observed.append(payload)
            return dict(prompt_eval_count=4, eval_count=1, done_reason="stop", message={"content":"x"})
        for mode in prompts.PROMPTS:
            prompts.generate(mode,"who","text",capture)
        for mode, payload in zip(prompts.PROMPTS,observed):
            self.assertEqual(payload["messages"][0]["content"],prompts.PROMPTS[mode])
            self.assertEqual(payload["messages"][1],observed[0]["messages"][1])
            self.assertEqual(payload["options"],prompts.base.OPTIONS)

    def test_tie_preserves_both_changes(self):
        row = changes({"x":{"a","b"},"y":{"a","c"}},"x","y")
        self.assertEqual((row["net"],row["lost"],row["gained"]),(0,"b","c"))

    def test_cited_turn_labels(self):
        self.assertEqual(cited_ids("[session_1 | date | D1:2] Lee: D1:3"),{"D1:2"})
