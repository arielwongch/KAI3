import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from types import SimpleNamespace
from unittest.mock import patch
import packing_ceiling as audit


def option(added, victim, net):
    keep = ({"p", "q"} - {victim}) | set(added)
    return dict(added=tuple(added), victim=victim, keep=keep, net=net)


class PackingCeilingTests(unittest.TestCase):
    def setUp(self):
        self.entries = [SimpleNamespace(text=i) for i in "pqabc"]
        self.tok = SimpleNamespace(count=len)
        self.base = option("a", "q", 10)
        for obj, name, fn in ((audit.search.mp, "ident", lambda e: e.text),
                              (audit.search, "render", lambda entries, ids: "".join(ids))):
            mock = patch.object(obj, name, fn)
            mock.start()
            self.addCleanup(mock.stop)

    def result(self, gold, *others):
        options = [self.base, *others]
        best = audit.ceiling(options, self.entries, self.tok, gold)
        return best, audit.repair(options, self.entries, self.tok, gold, self.base, best)

    def test_incoming_sufficient_even_if_best_changes_both(self):
        best, route = self.result({"b"}, option("b", "q", 2), option("b", "p", 3))
        self.assertEqual(best["victim"], "p")
        self.assertEqual(route, "incoming")

    def test_eviction_sufficient(self):
        _, route = self.result({"q"}, option("a", None, 1))
        self.assertEqual(route, "eviction")

    def test_joint_required(self):
        _, route = self.result({"q", "b"}, option("b", "q", 7), option("a", "p", 6),
                               option("b", "p", 3))
        self.assertEqual(route, "joint")

    def test_partial_improvement_is_not_completion(self):
        best, route = self.result({"q", "b", "c"}, option("b", "p", 1))
        self.assertEqual(best["ids"], ["q", "b"])
        self.assertEqual(route, "infeasible")

    def test_reader_overflow_rejects_perfect_option(self):
        with patch.object(audit.search, "render", lambda _, ids: "x" * (3201 if "c" in ids else 3200)):
            best, route = self.result({"c"}, option("c", "q", 5))
        self.assertEqual(best["keep"], self.base["keep"])
        self.assertEqual(route, "infeasible")
