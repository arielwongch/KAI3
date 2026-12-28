import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from b1_facts import active, ingest, pair, passes, read, timeline


class Fake:
    def embed(self, texts):
        return [[1.] for _ in texts]

    def chunks(self, text):
        return [text]

    def count(self, text):
        return len(text)

    def score(self, question, texts):
        return [1.] * len(texts)


class FactPilotTests(unittest.TestCase):
    def test_prefixes_and_retractions(self):
        f = Fake()
        for kind in ("correction", "change", "retraction", "unknown", "unchanged"):
            events = timeline("shirt colour", ("red", "blue", "green"), kind)
            _, current, versions, *_ = ingest(events, f, f, f)
            records = versions.inspect()["entries"]
            snapshot = lambda day: [r["text"] for r in records
                                     if active(r["metadata"], day) and r["text"].startswith("shirt")]
            self.assertEqual(snapshot(2), [] if kind == "unknown" else ["shirt colour = red"])
            if kind in ("retraction", "unknown"):
                self.assertFalse(snapshot(6))
            elif kind != "unchanged":
                self.assertEqual(snapshot(6), ["shirt colour = green"])

    def test_reader_hides_future_and_respects_withdrawal(self):
        docs = [*pair(1, "add", "shoe size", "seven"), *pair(3, "retract", "shoe size", None)]
        self.assertEqual(read(docs, "shoe size", 2), ("seven", "user-1"))
        self.assertEqual(read(docs, "shoe size", 3), (None, "user-3"))
        self.assertEqual(read(docs, "shirt colour", 3), (None, None))

    def test_gate(self):
        ref = dict(stale=3, historical=40, false_claim=0, wrong_source=0)
        view = dict(ref, stale=0, historical=38)
        self.assertTrue(passes(view, ref))
        for fail in (dict(stale=1), dict(historical=37), dict(false_claim=1), dict(wrong_source=1)):
            self.assertFalse(passes(dict(view, **fail), ref))
