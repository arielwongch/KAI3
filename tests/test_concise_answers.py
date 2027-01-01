import unittest

from experiments.reader import ConciseAnswers as reader
from experiments.evaluation.ConciseReview import labels


class ConciseTests(unittest.TestCase):
    def test_require_complete_unique_grades(self):
        row = dict(code="a", grade="full")
        for records in [[], [row, row], [dict(row, grade="unknown")]]:
            with self.assertRaises(ValueError):
                labels(records, "grade", {"a"}, {"full"})

    def test_change_only_system_message(self):
        requests = []
        def record(endpoint, payload):
            requests.append((endpoint, payload))
            return dict(done_reason="stop", prompt_eval_count=50, eval_count=1,
                        message={"content": "London"})
        reader.base.generate("Where?", "dialogue", record)
        reader.generate("Where?", "dialogue", record)
        control, new = requests
        self.assertEqual(new[1]["messages"][0]["content"], reader.SYSTEM)
        self.assertNotEqual(control, new)
        new[1]["messages"][0]["content"] = reader.base.SYSTEM
        self.assertEqual(control, new)

    def test_packet_deduplicates_and_hides_order(self):
        make = reader.review_item
        a = make("Who?", "Sam", ["Sam", "Max", "Sam"])
        self.assertEqual(a, make("Who?", "Sam", ["Max", "Sam"]))
        self.assertEqual(len(a["choices"]), 2)
        self.assertEqual(set(a), {"question","reference","choices"})

    def test_reader_refuses_truncation(self):
        def fake(*args):
            return dict(done_reason="stop", prompt_eval_count=reader.base.OPTIONS["num_ctx"])
        with self.assertRaises(ValueError):
            reader.generate("Who?", "x", fake)
