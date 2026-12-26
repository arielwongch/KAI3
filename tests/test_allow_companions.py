import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from allow_companions import proposals, same_parent, select


class CompanionTests(unittest.TestCase):
    def test_relax_only_parent_constraint(self):
        gains = {0: 4, 1: 3, 2: 2.4}
        args = gains, {0: 7, 1: 7, 2: 8}, lambda i: 400, gains
        old = proposals(*args, False)
        new = proposals(*args, True)
        self.assertEqual([r for r in new if r[1] != (0, 1)], old)
        self.assertEqual(new[0], (4, (0, 1)))

    def test_over_budget_companions_are_excluded(self):
        scores = {0: 4, 1: 3}
        rows = proposals(scores, {0: 7, 1: 7}, lambda i: 400 + i, scores, True)
        self.assertEqual([ids for _, ids in rows], [(0,), (1,)])

    def test_chronology_and_both_roles(self):
        def entry(i):
            return SimpleNamespace(text=f"[{i}] {'assistant' if i % 2 else 'user'}: skiing", metadata=dict(
                session_index=0, timestamp="today", dialogue_id=i))
        entries = [entry(i) for i in range(5)]
        pairs = [entries[:2], entries[2:3], entries[3:]]
        tok = SimpleNamespace(count=lambda s: s.count("["))
        rows = select(entries, pairs, [1], [2, 0], {2: 3, 0: 1},
                      {"0.0": 3, "0.1": 4, "2.0": 1, "2.1": 2}, "skiing", tok)
        self.assertFalse(same_parent(rows["message"]))
        self.assertEqual(rows["allow_both"]["added"], [0, 0])
        self.assertEqual(rows["allow_both"]["ids"], [0, 1, 2])

    def test_partial_additions_are_not_pairs(self):
        for ids in ([], [2], [2, 3]):
            self.assertFalse(same_parent(dict(added=ids)))
