import unittest
from types import SimpleNamespace
from unittest.mock import patch

from experiments.retrieval.UncoveredTermSearch import discover, encode, merge


def pair(i, text, session=0):
    return [SimpleNamespace(text="[user] "+text, metadata=dict(timestamp="", speaker="user",
                            dialogue_id=i, session_index=session))]


class DiscoveryTests(unittest.TestCase):
    def test_duplicate_hits_and_backfill(self):
        self.assertEqual(merge([1,2,3,4], [1,2,5,5]), [1,2,5,3])
        self.assertEqual(merge([1,2,3,4], [5,6,7]), [1,2,5,6])

    def test_no_missing_terms(self):
        self.assertEqual(discover([pair(1,"orchards"),pair(2,"orchards")],
                                  "orchards", {1}, {1}), [])

    def test_empty_search(self):
        hits = discover([pair(1,"rivers")], "orchards", set(), set())
        self.assertEqual(hits, [])
        self.assertEqual(merge([4,3,2,1], hits), [4,3,2,1])

    def test_blocked_hit_reveals_neighbors_within_session_in_time_order(self):
        pairs = [pair(1,"pear"),pair(2,"orchards"),pair(3,"apple"),pair(4,"apple",1)]
        self.assertEqual(discover(pairs, "orchards", set(), {2}), [1,3])

    @patch("experiments.retrieval.UncoveredTermSearch.lp.save")
    def test_cache_checks_text_and_id(self, save):
        cache = {}
        model = lambda: SimpleNamespace(score=lambda q,d: (dict.fromkeys(d,1.),))
        for docs in [{1:"apple"}, {1:"apple"}, {1:"pear"}, {2:"pear"}]:
            encode(cache, "orchards", docs, model)
        self.assertEqual(save.call_count, 3)
