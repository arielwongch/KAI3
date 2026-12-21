import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ObservationBanks import interleave, render, validate
from MemoryEntry import MemoryEntry


class CharCount:
    count = staticmethod(len)


class BankTest(unittest.TestCase):
    def setUp(self):
        self.turn = MemoryEntry("raw", dict(dialogue_id="D1:3", timestamp="1:00 on May 5", speaker="Kay"))
        self.raw = {"profiles": [["D1:3", "likes music"]], "episodes": [["D1:3", "sang yesterday"]]}

    def test_source(self):
        b = validate(self.raw, [self.turn])
        self.assertEqual(b["profiles"][0][1], "[D1:3 | May 5] Kay: likes music")
        self.raw["episodes"][0][0] = "D9:5"
        with self.assertRaises(ValueError):
            validate(self.raw, [self.turn])

    def test_balance(self):
        self.assertEqual(interleave([[1, 2, 3], [4, 5], []]), [1, 4, 2, 5, 3])

    def test_render(self):
        b = validate(self.raw, [self.turn])
        texts, n = render([b, b], "mixed", 200, CharCount())
        self.assertEqual(n, len("\n\n".join(texts)))
        self.assertEqual(len(texts), 2)
        self.assertEqual(render([b], "episodes", 200, CharCount())[0], texts[1:])
        self.assertEqual(len(render([b], "mixed", n-1, CharCount())[0]), 1)
        with self.assertRaises(ValueError):
            render([b], "mixed", 1, CharCount())

    def test_numeric_chronology(self):
        b = {"profiles": [("D10:1", "late"), ("D2:1", "early")], "episodes": []}
        self.assertEqual(render([b], "profiles", 20, CharCount())[0], ["early", "late"])


if __name__ == "__main__":
    unittest.main()
