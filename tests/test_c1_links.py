"""Controls for fixed note links and one-hop admission."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
import c1_links as c1


class LinksTest(unittest.TestCase):
    def test_source_and_session_isolation(self):
        docs = ["tuba saxophone", "tuba saxophone", "tuba", "violet"]
        graph = c1.links(docs, [1, 1, 2, 3])
        self.assertEqual(graph, [[2], [2], [0, 1], []])

    def test_empty_and_common_terms_get_no_edges(self):
        self.assertEqual(c1.links(["", "the and"], [1, 2]), [[], []])

    def test_top_four_deterministic(self):
        docs = ["trumpet"] * 8
        graph = c1.links(docs, list(range(len(docs))))
        self.assertEqual(graph[0], [1, 2, 3, 4])
        self.assertEqual(graph[-1], [0, 1, 2, 3])

    def test_no_recursive_promotions_or_duplicate_targets(self):
        ranking = list(range(100))
        graph = [[] for _ in ranking]
        graph[0], graph[1], graph[99] = [8, 99], [99, 66], [98]
        candidates, targets = c1.promote(ranking, graph)
        self.assertEqual(targets, [99, 66])
        self.assertEqual(candidates[:12], list(range(10)) + targets)
        self.assertNotIn(98, targets)
        self.assertEqual(sorted(candidates), ranking)
        self.assertEqual(ranking, list(range(100)))

    def test_shuffled_control_respects_degree_and_session(self):
        sessions = [2, 2, 2, 3, 4]
        graph = [[3, 4], [], [4], [0], [3, 1, 2]]
        controls = c1.controls(graph, sessions, "sample")
        self.assertEqual(controls, c1.controls(graph, sessions, "sample"))
        for i, row in enumerate(controls["shuffled"]):
            self.assertEqual(len(set(row)), len(graph[i]))
            self.assertTrue(all(sessions[i] != sessions[j] for j in row))
            self.assertTrue(all(sessions[i] == sessions[j] for j in controls["adjacent"][i]))

    def test_plain_ranking_matches_unlinked(self):
        ranking = list(reversed(range(70)))
        self.assertEqual(c1.promote(ranking, [[] for _ in ranking]), (ranking, []))
