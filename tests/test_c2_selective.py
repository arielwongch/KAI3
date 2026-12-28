from pathlib import Path
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from c2_selective import selective, sample_ids, lookup


class SelectiveLinks(unittest.TestCase):
    def test_exclude_previous_and_deduplicate(self):
        choices = ["OLD  QUERY", "old query", "Alpha", "alpha", "Beta"]
        indices = sample_ids("hist", choices, {"old query"}, 2)
        self.assertEqual(indices, sample_ids("hist", choices, {"old query"}, 2))
        self.assertEqual({choices[i].lower() for i in indices}, {"alpha", "beta"})
        with self.assertRaises(ValueError):
            sample_ids("hist", choices, {"old query"}, 3)

    def test_bridge_requires_shared_and_new_terms(self):
        graph = [[] for _ in range(14)]
        graph[0] = [10, 11, 12, 13]
        terms = [{"car"} for _ in graph]
        terms[10], terms[11] = {"wheel"}, {"car", "offtopic"}
        terms[12] = terms[13] = {"car", "wheel"}
        order, promoted = selective(list(range(14)), graph, terms, {"car", "wheel"})
        self.assertEqual(promoted, [12])
        self.assertEqual(order, [*range(10), 12, 10, 11, 13])

    def test_no_duplicates_or_recursion(self):
        graph = [[] for _ in range(14)]
        graph[0] = [4, 13]
        graph[1] = [13, 11]
        graph[13] = [12]
        terms = [{"car"} for _ in graph]
        for i in (4, 11, 12, 13):
            terms[i] = {"car", "wheel"}
        order, hits = selective(list(range(14)), graph, terms, {"car", "wheel"})
        self.assertEqual(hits, [13, 11])
        self.assertEqual(sorted(order), list(range(14)))

    def test_no_trigger_preserves_baseline(self):
        pairs = [[SimpleNamespace(text="[id] York", metadata={"dialogue_id":str(i), "timestamp":""})]
                 for i in range(3)]
        selected, calls = lookup(pairs, [2, 1, 0], {"2", "1"}, "York",
                                 SimpleNamespace(count=lambda text: len(text.split())))
        self.assertEqual((selected, calls), ([2, 1], 0))
