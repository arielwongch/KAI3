import json
import unittest

from experiments.fact_memory.EffectiveDates import (
    DEST, Change, Turn, corrected, evaluate, histories, preserve_amendment, probes, read, replay,
)


class EffectiveDates(unittest.TestCase):
    def test_hazel_source_visibility(self):
        fields, rows = next(histories())
        turn = Turn(6, "user", rows[5][0])
        self.assertEqual(preserve_amendment(turn, fields).writes[0].effective, 6)
        journal = corrected(turn, fields).writes
        self.assertEqual(journal, (Change("studio key", "Hazel", 3, 6),))
        self.assertIsNone(read(journal, fields[0], 5, 3))
        self.assertIsNone(read(journal, fields[0], 6, 2))
        self.assertEqual(read(journal, fields[0], 6, 3), journal[0])

    def test_invalid_and_blocked(self):
        fields, rows = list(probes())[1]
        for day in range(3, 8):
            with self.subTest(day=day):
                plan = corrected(Turn(day, "user", rows[day-1][0]), fields)
                self.assertFalse(plan.writes)
                self.assertEqual(plan.flag, day in (3, 4, 6))
        self.assertFalse(corrected(Turn(6, "assistant", rows[9][0]), fields).writes)

    def test_unchanged_control_turns(self):
        for fields, rows in histories():
            for day, (text, *_) in enumerate(rows, 1):
                if not text.startswith("As of"):
                    turn = Turn(day, "user", text)
                    self.assertEqual(corrected(turn, fields), preserve_amendment(turn, fields))

    def test_delayed_review_cannot_reverse_reinstatement(self):
        fields, rows = next(probes())
        for imperfect in (False, True):
            hits, stats = replay(fields, rows, corrected, "fifo", imperfect)
            self.assertEqual(stats["service"], [(2, 2), (9, 3)])
            self.assertEqual(stats["delayed_fixes"], int(not imperfect))
            self.assertNotIn((3, fields[0]), hits)
            for day in range(4, 11):
                self.assertIn((day, fields[0]), hits)
            self.assertEqual(stats["historical_hits"], 20)

    def test_paired_results(self):
        results = evaluate()
        self.assertEqual(json.loads(json.dumps(results)), json.loads((DEST / "results.json").read_text()))
        for group in results.values():
            for pairs in group.values():
                for pair in pairs.values():
                    self.assertFalse(pair["current_losses"])
                    self.assertFalse(pair["historical_losses"])
                    self.assertEqual(pair["corrected"].get("erased", 0), 0)


if __name__ == "__main__":
    unittest.main()
