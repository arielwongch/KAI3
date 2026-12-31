import unittest

from experiments.evaluation.CompactionAudit import builds, reader_baseline, summarize


def fixture():
    cases = [dict(sample_id="s", case_state="judged_correct",
                  diagnostics=dict(ingestion_id=uid, supplied_context="é")) for uid in ("a", "b")]
    event = dict(committed=True, attempts=[dict(status="ok")], before_tokens=10,
                 after_tokens=3, tokenizer=dict(id="t"))
    memories = [dict(sample_id="s", formation_complete=True, compaction_source_sha256="hash",
                     ingestion=dict(ingestion_id=uid, final_storage=dict(stored_text_bytes=2),
                                    compaction_events=[event] if uid == "a" else []))
                for uid in ("a", "b")]
    return dict(cases=cases, memories=memories, run_id="run", dataset_hash="dataset")


class CompactionAudit(unittest.TestCase):
    def test_reuse_keeps_both_ingestions_and_one_context(self):
        data = fixture()
        result = summarize("example", data, list(builds(data)))
        self.assertEqual(reader_baseline(data), {"s": 2})
        self.assertEqual((result["used"], result["histories"]), (2, 1))
        self.assertEqual((result["text_bytes"], result["reader_bytes"]), (2, 2))
        self.assertEqual(result["rewrite_pct"], 30)
        self.assertEqual(result["missing_token_totals"], 2)

    def test_equal_length_different_reader_text_rejected(self):
        data = fixture()
        data["cases"][1]["diagnostics"]["supplied_context"] = "ab"
        with self.assertRaises(ValueError):
            summarize("example", data, list(builds(data)))
        with self.assertRaises(ValueError):
            reader_baseline(data)

    def test_cross_link_and_missing_build_rejected(self):
        data = fixture()
        data["cases"][0]["sample_id"] = "other"
        with self.assertRaisesRegex(ValueError, "Cross-conversation"):
            list(builds(data))
        data["memories"].pop(0)
        with self.assertRaisesRegex(ValueError, "Missing reader"):
            list(builds(data))

    def test_failed_attempt_is_charged_but_excluded_from_reader_footprint(self):
        data = fixture()
        data["cases"].pop(0)
        failed = data["memories"][0]
        failed["formation_complete"] = False
        ingestion = failed["ingestion"]
        ingestion.update(memory_tokens=64, provider_requests=[dict(usage_complete=False)])
        ingestion["compaction_events"][0].update(
            committed=False, attempts=[dict(status="invalid", validation_error="over_budget")])
        rows = list(builds(data))
        self.assertEqual(rows[0]["last_failure"], "over_budget")
        result = summarize("example", data, rows)
        self.assertEqual((result["recorded_tokens"], result["unknown_usage"]), (64, 1))
        self.assertEqual((result["failed"], result["reader_bytes"]), (1, 2))
        self.assertIsNone(result["rewrite_pct"])
