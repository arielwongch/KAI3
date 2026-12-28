import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
import a49_incoming as audit


RANKED = [(0, "assistant", 8), (1, "user", 7), (2, "assistant", 6),
          (3, "user", 5), (4, "assistant", 4), (5, "user", 3),
          (6, "user", 2), (7, "user", 1)]


def option(added, victim=None, net=0):
    return dict(added=added, keep=set(added), victim=victim, net=net)


class IncomingTests(unittest.TestCase):
    def setUp(self):
        self.entries = [SimpleNamespace(key=i, text=str(i)) for i in range(8)]
        self.tok = SimpleNamespace(count=len)
        for obj, name, fn in ((audit.search.mp, "ident", lambda e: e.key),
                              (audit.search, "render", lambda entries, ids: "".join(map(str, ids)))):
            mock = patch.object(obj, name, fn)
            mock.start()
            self.addCleanup(mock.stop)

    def choose(self, mode, base, *others):
        best = audit.select(RANKED, base, [base, *others], self.entries, self.tok, mode)
        return best["added"]

    def test_guard_uses_mixed_rank_or_reply_rank(self):
        base = option((0, 2, 4))
        self.assertEqual(audit.targets(RANKED, base, "protected"), ({1, 3, 5}, {0}))
        self.assertEqual(audit.targets(RANKED, base, "strict"), ({1, 3, 5}, {0, 2}))
        self.assertEqual(audit.targets(RANKED, option((4,)), "strict")[1], set())

    def test_preference_and_guard(self):
        opts = [option((0, 2), net=10), option((0, 2, 1)), option((0, 1, 3)), option((1, 3, 5))]
        self.assertEqual(self.choose("users", *opts), (1, 3, 5))
        self.assertEqual(self.choose("protected", *opts), (0, 1, 3))
        self.assertEqual(self.choose("strict", *opts), (0, 2, 1))

    def test_eviction_and_no_eviction_frozen(self):
        for victim in (None, 9):
            base = option((0, 2), victim)
            self.assertEqual(self.choose("users", base, option((1, 3, 5), 10)), base["added"])

    def test_reader_budget_and_tiebreak(self):
        with patch.object(audit.search, "render", lambda _, ids: "x" * (3201 if 5 in ids else 3200)):
            self.assertEqual(self.choose("users", option((1,), net=4), option((3,), net=5),
                                         option((1, 3, 5), net=6)), (3,))

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            audit.targets(RANKED, option(()), "unknown")
