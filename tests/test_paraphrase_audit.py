import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from paraphrase_audit import compare, probe, ROUTERS


class ParaphraseTests(unittest.TestCase):
    def test_ambiguous_or_mixed_no_target(self):
        for target in ("both", "unknown"):
            r = probe("example", target, "my question", "your advice", ROUTERS["original"])
            self.assertEqual((r["scored"], r["correct"], r["flip"]), (0, "", 1))

    def test_paired_credit(self):
        row = probe("personal", "user_first", "my question", "your advice", ROUTERS["original"])
        self.assertEqual((row["correct"], row["both_correct"]), (1, 0))

    def test_opposing_effects_do_not_cancel_in_diagnostics(self):
        def result(hit):
            return dict(complete=int(hit), context=str(hit), kind="example", reader=123)
        first = dict(prior=result(False), pair_keyword=result(True), user_first=result(False))
        second = dict(prior=result(False), pair_keyword=result(False), user_first=result(True))
        routes = dict(original={m: "pair_keyword" for m in ROUTERS},
                      rewrite={m: "user_first" for m in ROUTERS})
        rows = compare(dict(original=first, rewrite=second), routes, "stress", "a")
        self.assertEqual(rows[0]["route_delta"], 0)
        self.assertEqual(rows[0]["lost"], 1)
        self.assertEqual(rows[-1]["retrieval_delta"], -1)
        self.assertEqual(rows[-1]["route_delta"], 1)
        self.assertEqual(rows[-1]["lost"], 0)
