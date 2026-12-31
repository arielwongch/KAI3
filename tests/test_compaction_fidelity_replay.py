import unittest
from experiments.evaluation import CompactionFidelity as f


class FidelityReplay(unittest.TestCase):
    def test_paired_scores(self):
        data = list(f.joined("heldout", f.load("heldout"), f.load("heldout-scores")))
        rows = [r for key, pair in data for r in f.compare(key, pair)]
        for probes, expected in ((f.FACTS[:-1], (60, 47, 56, 10, 1)),
                                 (["natural"], (6, 4, 4, 1, 1)),
                                 (["unknown"], (12, 12, 12, 0, 0))):
            group = [r for r in rows if r["probe"] in probes]
            self.assertEqual((len(group), sum(r["control"] for r in group),
                              sum(r["recent_b"] for r in group),
                              sum(r["delta"] == 1 for r in group),
                              sum(r["delta"] == -1 for r in group)), expected)

    def test_modified_input(self):
        records = f.load("dev")
        records[1]["snapshots"]["final"] += "!"
        with self.assertRaisesRegex(ValueError, "Unlinked"):
            list(f.joined("dev", records, f.load("dev-scores")))

    def test_duplicate_schedule(self):
        scores = f.load("dev-scores")
        scores[2]["key"] = scores[1]["key"]
        with self.assertRaisesRegex(ValueError, "schedule"):
            list(f.joined("dev", f.load("dev"), scores))

    def test_session_exclusion(self):
        data = {q: dict(haystack_session_ids=[s], answer_session_ids=[s],
                        answer="yes", question_type="temporal-reasoning")
                for q, s in (("x", "s"), ("y", "answer_s"), ("z", "t"))}
        self.assertEqual([r["history"] for r in f.screen(data, {"x"})], ["z"])
