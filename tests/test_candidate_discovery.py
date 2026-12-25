import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from candidate_discovery import exploratory, expansions, distance, a5


class DiscoveryTests(unittest.TestCase):
    def test_prefix_exclusion_and_unique_budget(self):
        modes = expansions([0], [1], [0, 1, 2, 2, 3], [1, 3, 4, 5], [1, 0, 7, 6, 4, 3, 2, 5])
        self.assertEqual(modes["frozen"], [])
        self.assertEqual(modes["lexical"], [2, 3])
        self.assertEqual(modes["neighbors"], [3, 4, 5])
        self.assertEqual(modes["combined"], [2, 3, 4, 5])
        self.assertEqual(modes["deeper"], [7, 6, 4, 3])

    def test_cap_and_backfill(self):
        modes = expansions([0], [1], range(15), range(5, 30), range(30))
        self.assertEqual(modes["combined"], list(range(2, 18)))
        self.assertEqual(len(modes["deeper"]), 16)

    def test_neighbors_respect_session_boundaries(self):
        pairs = [[SimpleNamespace(metadata={"session_index": i})] for i in [0, 1, 1, 2]]
        self.assertEqual(a5.search(pairs, [1], "", "neighbors", "session_index"), [2])

    def test_empty_and_distance(self):
        modes = expansions([1], [0], [], [0], [0, 1, 2])
        self.assertTrue(all(not v for v in modes.values()))
        self.assertEqual(distance([4, 3], 3), 2)
        self.assertEqual(distance([4, 3], 0), "")
    def test_pool_neighbors_skip_boundaries_and_occupied_pairs(self):
        pairs = [[SimpleNamespace(metadata={"session_index": i})] for i in [0, 1, 1, 1, 1, 2]]
        modes, all_near = exploratory(pairs, [1], [2], [2, 1, 5, 4], 1)
        self.assertEqual(all_near, [3, 4])
        self.assertEqual(modes, dict(lexical_depth=[5], pool_neighbors=[3]))
