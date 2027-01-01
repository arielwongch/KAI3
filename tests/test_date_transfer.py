import json
import unittest

from experiments.fact_memory import DateTransfer as dates


class DateTransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = dates.evaluate()

    def test_saved_results_and_budget(self):
        self.assertEqual(json.loads(json.dumps(self.runs)),
                         json.loads((dates.DEST / "results.json").read_bytes()))
        for runs in self.runs.values():
            for mode, pair in runs.items():
                self.assertEqual(pair["reads"], 24)
                for writer in ("guard", "repair"):
                    stats = pair[writer]
                    self.assertEqual(stats["flags"], len(stats["requests"]))
                    self.assertLessEqual(len(stats["service"]), 0 if mode == "auto" else 2)
                    for i, (day, source) in enumerate(stats["service"]):
                        self.assertEqual(source, stats["requests"][i])
                        self.assertGreaterEqual(day, max(source, 1 + 8 * i))

    def test_one_day_replacement_and_ambiguity(self):
        _, fields, turns = next(dates.histories())
        journal = []
        for day, (text, *_) in enumerate(turns, 1):
            plan = dates.b8.corrected(dates.b8.Turn(day, "user", text), fields)
            journal.extend(plan.writes)
            if day == 8:
                self.assertEqual(plan.writes[0].value, "Pine")  # Known false assertion.
        self.assertEqual([dates.b8.read(journal, fields[0], 12, day).source
                          for day in (7, 8, 9)], [6, 11, 9])

    def test_competition_and_failed_second_review(self):
        busy = self.runs["harbor_busy"]
        self.assertEqual(busy["fifo"]["guard"]["service"], [(5, 5)])
        self.assertEqual(busy["fifo"]["repair"]["service"], [(3, 3), (9, 5)])
        self.assertEqual(busy["fifo"]["historical_losses"], [])
        self.assertEqual(busy["imperfect"]["historical_losses"], [(5, "dock key")])
        theatre = self.runs["theatre_busy"]["fifo"]
        self.assertEqual(theatre["repair"]["requests"], [3, 4, 5])
        self.assertEqual(theatre["repair"]["service"], [(3, 3), (9, 4)])
        self.assertEqual(theatre["current_losses"], [(5, "seat label"), (6, "seat label")])
