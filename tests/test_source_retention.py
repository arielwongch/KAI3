import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from source_retention import pack


def run_case(texts, question, novelty=False, strict=False, cap=3200, pairs=None, tok=None):
    entries = [SimpleNamespace(text=f"[{i}] user: {s}", metadata=dict(
        dialogue_id=i, session_index=0, timestamp="today")) for i, s in enumerate(texts)]
    groups = [[entries[i] for i in p] for p in pairs] if pairs else [[e] for e in entries]
    return pack(entries, groups, {0, 1}, list(range(2, len(groups))), question,
                tok or SimpleNamespace(count=lambda s: s.count("[")), novelty, strict, cap)


class RetentionTests(unittest.TestCase):
    def test_replacement_is_not_preservation(self):
        texts = ["sailing", "orchids", "orchids"]
        standard = run_case(texts, "sailing orchids", cap=2)
        self.assertEqual(standard["ids"], [0, 2])
        self.assertEqual(standard["lost_terms"], 1)
        self.assertEqual(run_case(texts, "sailing orchids", strict=True, cap=2)["ids"], [0, 1])

    def test_duplicate_source_can_go(self):
        row = run_case(["orchids", "orchids", "sailing"], "sailing orchids", strict=True, cap=2)
        self.assertEqual(row["ids"], [0, 2])

    def test_novelty_is_recomputed(self):
        texts = ["orchids", "roses", "sailing", "sailing", "hiking"]
        q = "orchids roses sailing hiking"
        self.assertEqual(run_case(texts, q)["added"], [2, 3])
        self.assertEqual(run_case(texts, q, novelty=True)["added"], [2, 4])

    def test_one_per_pair_and_no_unmatched_filler(self):
        row = run_case(["orchids", "roses", "sailing", "sailing", "hiking"], "sailing",
                       pairs=[[0], [1], [2, 3], [4]])
        self.assertEqual(row["ids"], [0, 1, 2])

    def test_budget_includes_separator(self):
        tok = SimpleNamespace(count=lambda s: 799 if "sailing" in s else 1)
        row = run_case(["orchids", "roses", "sailing", "hiking"], "sailing hiking", tok=tok)
        self.assertEqual(row["incoming"], 800)
        self.assertEqual(row["added"], [2])
