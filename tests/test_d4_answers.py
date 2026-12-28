import sys
import unittest
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from types import SimpleNamespace
from unittest.mock import patch
from d4_answers import OPTIONS, generate, route, select
from d4_audit import contains_reference, paired_interval, selected_cap, summarize


class D4Tests(unittest.TestCase):
    def test_phrase_check_is_contiguous_and_nonempty(self):
        self.assertEqual(contains_reference("She said four years.", "Four years"), 1)
        self.assertEqual(contains_reference("four more years", "four years"), 0)
        self.assertEqual(contains_reference("anything", ""), 0)

    def test_frozen_sample_excludes_known_and_unanswerable(self):
        qa = [dict(question=q, category=c, answer="ok", evidence=["D1:1"])
              for q, c in ((" Known  text ", 2), ("Unknown", 5), ("eligible", 4))]
        sample = {"conv-1": {"qa": qa}}
        self.assertEqual(select(sample, {"known text"}, 1), {"conv-1": [2]})
        with self.assertRaises(ValueError):
            select(sample, {"known text"}, 2)

    def test_selection_deduplicates_across_conversations(self):
        qa = dict(question="Same?", category=1, answer="ok", evidence=["D1:1"])
        with self.assertRaises(ValueError):
            select({k:{"qa":[qa]} for k in ("one","two")}, set(), 1)

    def test_reader_receives_visible_text_and_question(self):
        def fake(path, payload):
            self.assertEqual(path, "chat")
            self.assertEqual(payload["messages"][1]["content"], "Dialogue:\npage\n\nQuestion: what?")
            return dict(prompt_eval_count=40, eval_count=48, done_reason="length",
                        message={"content":" output "})
        result = generate("what?", "page", fake)
        self.assertEqual(result["answer"], "output")
        self.assertEqual(result["stop"], "length")

    def test_window_overflow(self):
        with self.assertRaises(ValueError):
            generate("?", "visible", lambda *_:dict(prompt_eval_count=OPTIONS["num_ctx"]))

    def test_decision_uses_only_first_page(self):
        pairs = [[SimpleNamespace(text="[id] "+t, metadata=dict(dialogue_id=i,timestamp=""))]
                 for i,t in enumerate(("Tokyo", "Paris"))]
        job = ("id", pairs, [0,1], {"ids":[0,1]}, {"question":"Paris?", "answer":"Tokyo"})
        model = SimpleNamespace(predict_proba=lambda _: np.array([[0.8,0.2]]))
        with patch("d2_reader.d1.FIRST", 2):
            r = route(job, SimpleNamespace(count=lambda s:len(s.split())), model)
        self.assertEqual(selected_cap("rule", r), 6000)
        self.assertEqual(selected_cap("learned", r), 3200)
        with self.assertRaises(ValueError):
            selected_cap("invalid", r)

    def test_paired_cost_and_score(self):
        rows = [dict(key="one",sid="conv",category=2,mode=mode,cap=cap,token_f1=score,
                     output=10,prompt=prompt,whole_f1=score,complete=1,em=0,clipped=0,ms=1.)
                for mode,cap,prompt,score in (("small",3200,50,0.6),("wide",6000,90,0.7),
                                             ("rule",3200,50,0.6),("learned",6000,90,0.7))]
        self.assertEqual(paired_interval(rows,"token_f1"), (-0.1,-0.1,-0.1))
        result = list(summarize(rows))[2]
        self.assertEqual(result["saved"],0.4)
        self.assertEqual(result["passed"],0)
