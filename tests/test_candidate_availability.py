import unittest
from types import SimpleNamespace

from experiments.packing import CandidateAvailability as pool


def unit(name, session=1):
    return [SimpleNamespace(metadata=dict(dialogue_id=name, session=session))]


class CandidateAvailabilityTests(unittest.TestCase):
    def test_ranks_are_one_based_and_units_can_contain_two_turns(self):
        units = [unit("A") + unit("B"), unit("C")]
        self.assertEqual(pool.positions(units, [1, 0]), ({"A": 0, "B": 0, "C": 1}, {1: 1, 0: 2}))

    def test_reject_ambiguous_owner_or_incomplete_order(self):
        with self.assertRaises(ValueError):
            pool.positions([unit("A"), unit("A")], [0, 1])
        with self.assertRaises(ValueError):
            pool.positions([unit("A"), unit("B")], [0])

    def test_neighbors_exclude_cross_session_and_wraparound(self):
        units = [unit("A"), unit("B"), unit("C", 2), unit("D")]
        self.assertEqual(pool.neighbors(units, [0, 2]), {1})
        self.assertEqual(pool.neighbors(units, [3]), set())

    def test_priority_protects_anchors_and_preserves_ties(self):
        self.assertEqual(pool.priority([3, 1, 2, 0, 4], {3, 0}, {2, 0, 4}), [3, 0, 2, 4, 1])

    def test_missing_reasons(self):
        self.assertEqual([pool.classify(r, 12) for r in (None, 11, 13)], ["absent", "skipped", "tail"])
