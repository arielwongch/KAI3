import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from wider_proposals import neighbors
from shortlist_search import select, users, choices, choose
from unittest.mock import patch


def entry(i, role):
    return SimpleNamespace(text=f"[{i}] {role}: hiking", metadata=dict(
        session_index=0, timestamp="today", dialogue_id=i, speaker=role))


class WiderProposalTests(unittest.TestCase):
    def test_neighbors_preserve_size_and_exclusions(self):
        pairs = [[entry(i, "user")] for i in range(22)]
        pool = list(range(10, 18))
        changed = neighbors(pairs, [1, 4], pool)
        self.assertEqual(changed[:6], pool[:6])
        self.assertEqual(len(set(changed)), 8)
        self.assertEqual(set(changed)-set(pool), {0, 9})
        self.assertFalse(set(changed) & {1, 4})

    def test_neighbors_cannot_cross_sessions_or_change_role(self):
        pairs = [[entry(i, "user")] for i in range(7)]
        pairs[0][0].metadata["session_index"] = 1
        pairs[2][0].metadata["speaker"] = "assistant"
        self.assertEqual(neighbors(pairs, [1], [3, 4, 5, 6]), [3, 4, 5, 6])

    def test_rank_user_component(self):
        pairs = [[entry(0, "user"), entry(1, "assistant")], [entry(2, "user")]]
        rank = users(pairs, [0, 1], {0: 20, 1: 3}, {"0.0": 2, "0.1": 30})
        self.assertEqual(list(rank), [2, 0])

    def test_shortlist_is_not_a_slot_limit(self):
        entries = [entry(i, "user") for i in range(10)]
        scores = {i: i for i in range(2, 10)}
        args = entries, [[e] for e in entries], [0, 1], scores, {0: -5, 1: 3}, "hiking"
        row, _ = select(*args, SimpleNamespace(count=len))
        self.assertEqual(row["ids"], [0, 1, 7, 8, 9])
        options = list(choices(*args, SimpleNamespace(count=lambda text: 300)))
        self.assertTrue(all(len(o["added"]) <= 2 and 0 in o["keep"] for o in options))

    def test_ties_check_reader_cost(self):
        entries = [entry(i, "user") for i in range(3)]
        opts = [dict(keep={0, i}, net=1) for i in (1, 2)]
        with patch("shortlist_search.render", side_effect=lambda e, ids: "a"*(5-ids[-1])):
            row, tested = choose(opts, entries, SimpleNamespace(count=len), lambda o: o["net"])
        self.assertEqual((row["ids"], tested), ([0, 2], 2))

    def test_skip_infeasible_winner(self):
        entries = [entry(i, "user") for i in range(3)]
        opts = [dict(keep={0, 1}, net=4), dict(keep={0}, net=1)]
        with patch("shortlist_search.render", side_effect=lambda e, ids: "a"*(2000*len(ids))):
            row, _ = choose(opts, entries, SimpleNamespace(count=len), lambda o: o["net"])
        self.assertEqual(row["ids"], [0])
