import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from types import SimpleNamespace
from unittest.mock import patch

from d2_reader import decide, first_page
from d2_audit import compare, summarize
from d2_sanity import reversed_question


class ReaderTest(unittest.TestCase):
    def test_sufficient_maps_to_skip_without_changing_primary_prompt(self):
        def fake(_, body):
            self.assertEqual(body["format"]["required"], ["sufficient"])
            self.assertIn("sufficient=true", body["messages"][0]["content"])
            return dict(message=dict(content='{"sufficient":true}'), done_reason="stop",
                        prompt_eval_count=125, eval_count=5)

        def alternate(path, body):
            result = reversed_question(path, body, fake)
            self.assertEqual(body["format"]["required"], ["search"])
            return result
        self.assertEqual(decide("Which?", "visible", alternate)["call"], 0)

    def test_boolean_response(self):
        def fake(path, body):
            self.assertEqual(path, "chat")
            self.assertEqual(body["messages"][1]["content"], "Archive:\nvisible\n\nQuestion: Where?")
            return dict(message=dict(content='{"search":false}'), done_reason="stop",
                        prompt_eval_count=125, eval_count=5)
        self.assertEqual(decide("Where?", "visible", fake)["call"], 0)

    def test_fail_closed(self):
        for raw, finish in [('{"search":1}', 'stop'), ('{"search":true}', 'length'),
                            ('{"search":"false"}', 'stop'), ('{"search":true,"a":0}', 'stop')]:
            with self.assertRaises(ValueError):
                decide("", "", lambda *_:dict(message=dict(content=raw), done_reason=finish,
                                             prompt_eval_count=125, eval_count=5))

    def test_page_uses_only_initial_prefix(self):
        pairs = [[SimpleNamespace(metadata={"dialogue_id":i}, text=text)]
                 for i,text in enumerate(["one", "two", "never", "unseen"])]
        with patch("d2_reader.d1.FIRST", 8):
            page = first_page(("test", pairs, [1,0,2,3], {"ids":[0,1,2]}), SimpleNamespace(count=len))
        self.assertEqual(page, "one\n\ntwo")

    def test_join_and_win_direction(self):
        def action(c):
            return dict(complete=c, required=1, tokens=2500, found=c, calls=c,
                        search_ms=c, first_tokens=2000)
        controls = {("k","single"):action(0), ("k","always"):action(1), ("k","selective"):action(0)}
        for call in (0,1):
            req = dict(first=2000, call=call, prompt=2100, output=5, ms=1)
            rows = list(compare("pilot", "k", controls, req))
            summary = list(summarize(rows))
            self.assertEqual(summary[-1]["wins"], call)
            self.assertEqual(summary[-1]["calls"], call)
            self.assertEqual(summary[-1]["prompt"], 2100)
