import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from DialogueArchive import DialogueArchive, fuse, order
from MemoryEntry import MemoryEntry


class Fixture:
    count = staticmethod(len)

    def chunks(self, text):
        return [text]

    def embed(self, texts):
        return [[1., 0.] if "boat" in t or "ship" in t else [0., 1.] for t in texts]


def entry(i, text, session=1):
    return MemoryEntry(f"[{i}] {text}", dict(session=session, timestamp="May", dialogue_id=str(i)))


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.rows = [entry(1, "pear"), entry(2, "boat"), entry(3, "plum", 2)]
        self.index = DialogueArchive(self.rows, Fixture(), embedder=Fixture())

    def test_rank(self):
        ranks, _ = self.index.rank("ship")
        self.assertEqual(ranks["dense"][0], 1)
        self.assertEqual(ranks["bm25"], [])
        self.assertEqual(ranks["fusion"], ranks["dense"])
        self.assertEqual(self.index.rank("plum")[0]["bm25"], [2])
        self.assertEqual(order(fuse([.5, .4, .1], [0., 1., 0.]))[0], 1)

    def test_rounds_respect_sessions(self):
        archive = DialogueArchive(self.rows[1:], Fixture(), 2, Fixture())
        self.assertEqual(len(archive.units), 2)
        archive = DialogueArchive(self.rows, Fixture(), 2, Fixture())
        self.assertEqual([len(u) for u in archive.units], [2, 1])
        self.assertEqual(archive.pack([0], 10), ([], 0))

    def test_budget_and_chronology(self):
        rows, n = self.index.pack([2, 0, 1], 23, "abc")
        self.assertEqual([e.text for e in rows], ["abc", "[1] pear", "[3] plum"])
        self.assertEqual(n, 23)
        with self.assertRaises(ValueError):
            self.index.pack([1], 1, "abc")
        self.assertEqual(self.index.pack([1], 3, "abc")[1], 3)

    def test_archive_detached(self):
        self.rows[0].text = "changed"
        self.index.pack([0], 10)[0][0].text = "changed"
        self.assertEqual(self.index.pack([0], 10)[0][0].text, "[1] pear")


if __name__ == "__main__":
    unittest.main()
