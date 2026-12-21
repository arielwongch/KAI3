import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ArchiveRankers import PairGraph, graph_rank, mmr, transition, window
from MemoryEntry import MemoryEntry


class RankerTests(unittest.TestCase):
    def test_window(self):
        index = SimpleNamespace(units=[[MemoryEntry("t", {"session": s})] for s in [1, 1, 2, 2, 2]])
        self.assertEqual(list(window(index, [2, 4, 1, 0, 3])), [2, 3, 4, 1, 0])
        index.units[0].extend(index.units[1])
        with self.assertRaises(ValueError):
            list(window(index, [0]))

    def test_diversity(self):
        cosine = np.array([[1, 1, 0], [1, 1, 0], [0, 0, 1]])
        self.assertEqual(list(mmr([1, 0, 2], cosine)), [1, 2, 0])
        self.assertEqual(list(mmr([1, 0, 2], cosine, 1)), [1, 0, 2])
        with self.assertRaises(ValueError):
            list(mmr([0], cosine, -1))

    def test_isolates(self):
        edges = transition(np.eye(4))
        np.testing.assert_allclose(edges, np.eye(4))
        self.assertEqual(graph_rank([1, 2, 0, 3], edges), [1, 2, 0, 3])

    def test_graph_promotes_link(self):
        links = np.zeros((15, 15))
        links[:12, 14] = 1
        matrix = transition(links)
        np.testing.assert_allclose(matrix.sum(axis=1), 1)
        rank = graph_rank(list(range(15)), matrix)
        self.assertLess(rank.index(14), rank.index(12))
        self.assertEqual(sorted(rank), list(range(15)))

    def test_chunked_unit_and_empty_vocabulary(self):
        index = SimpleNamespace(vectors=np.array([[1., 0.], [0., 1.], [0., 1.]]),
                                starts=np.array([0, 2]), units=[[MemoryEntry("[1] a")],
                                                            [MemoryEntry("[2] the")]])
        g = PairGraph(index)
        self.assertAlmostEqual(g.cosine[0, 1], 2**-.5)
        np.testing.assert_allclose(g.graph, [[0, 1], [1, 0]])


if __name__ == "__main__":
    unittest.main()
