import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from fixed_eviction import a10, stricter


def setup_pack(words, cap):
    pairs = [[SimpleNamespace(text=f"[{i}] user: {text}",
                              metadata=dict(dialogue_id=i, session_index=0))]
             for i, text in enumerate(words)]
    tok = SimpleNamespace(count=lambda text: text.count("["))
    q = "sailing painting hiking"
    return a10.Pack(pairs, list(range(len(words)-1)), q, tok, "session_index", cap), q


class FixedEvictionTests(unittest.TestCase):
    def test_same_incoming_different_eviction(self):
        pack, q = setup_pack(["painting", "painting", "sailing", "sailing"], 3)
        standard = pack.try_pack((3,))
        strict, rejected = stricter(pack, q, (3,))
        self.assertFalse(rejected)
        self.assertEqual(standard["ids"], [0, 1, 3])
        self.assertEqual(strict["ids"], [0, 2, 3])
        self.assertEqual(standard["added"], strict["added"])

    def test_rejection_returns_intact_original(self):
        pack, q = setup_pack(["painting", "sailing", "sailing"], 2)
        self.assertEqual(pack.try_pack((2,))["ids"], [0, 2])
        strict, rejected = stricter(pack, q, (2,))
        self.assertTrue(rejected)
        self.assertEqual(strict["ids"], [0, 1])
        self.assertEqual(strict["incoming"], 0)

    def test_free_space_keeps_both(self):
        pack, q = setup_pack(["painting", "sailing", "sailing"], 3)
        self.assertEqual(stricter(pack, q, (2,)), (pack.try_pack((2,)), False))

    def test_repeated_terms_can_still_be_evicted(self):
        pack, q = setup_pack(["sailing", "sailing", "hiking"], 2)
        self.assertEqual(stricter(pack, q, (2,)), (pack.try_pack((2,)), False))
