import unittest
from types import SimpleNamespace

from experiments.packing import QualifierReplay as q


def turn(i, body, who="A", session="s"):
    return SimpleNamespace(text=f"[May 2023] {who}: {body}",
                           metadata=dict(dialogue_id=str(i), session=session, speaker=who))


class QualifierTests(unittest.TestCase):
    def test_only_same_session_speaker_change_and_body(self):
        for a in [turn(1, "today?", "B"), turn(1, "yesterday", session="other"),
                  turn(1, "fine\nImage caption: Yesterday?")]:
            self.assertEqual(q.boundaries([[a], [turn(2, "yes", "B")]], [1, 0]), {})
        pairs = [[turn(1, "as a kid?")], [turn(2, "yes", "B")]]
        self.assertEqual(q.boundaries(pairs, [1, 0]), {0: ("1", "2", True)})

    def test_priority_and_permutation(self):
        rank = list(range(8, 16)) + list(range(8))
        cues = {7: ("a", "b", False), 4: ("c", "d", True),
                5: ("e", "f", True), 6: ("g", "h", False)}
        order, chosen = q.reserve(rank, cues, {"c"})
        self.assertEqual(chosen, [5, 7])
        self.assertEqual(order, rank[:8] + [5, 7, 0, 1, 2, 3, 4, 6])
        with self.assertRaises(ValueError):
            q.reserve([0, 0], {}, set())

    def test_recount_may_remove_last_pair(self):
        index = SimpleNamespace(units=[[turn(1, "a"*2000)], [turn(2, "b"*1500)]],
                                tokenizer=SimpleNamespace(count=len), length=[1500, 1500])
        ids, text, n = q.pack(index, [0, 1])
        self.assertEqual(ids, ["1"])
        self.assertEqual(n, len(text))
        self.assertLessEqual(n, q.CAP)

    def test_boundary_increase_can_cost_complete_set(self):
        r = q.score({"b", "c"}, {0: ("a", "b", True)}, {"b", "c"}, {"a", "b"})
        self.assertEqual((r["fixed_complete"], r["reserved_complete"]), (1, 0))
        self.assertEqual((r["reserved_temporal"], r["lost_marked"]), (1, "c"))
