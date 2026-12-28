import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from b2_wiki import Change, Turn, Wiki, extract, rebuild


class WikiTest(unittest.TestCase):
    def test_role_and_statement_filter(self):
        for role, text in (("assistant", "My desk is D."), ("user", "My desk is D?"),
                           ("user", "If my desk is D, check."), ("user", "From day 8 my desk is G.")):
            self.assertIsNone(extract(Turn(4, role, text)))

    def test_both_dates(self):
        wiki = Wiki()
        for day, text in [(1, "My desk is A."), (5, "Since day 3 my desk is B."),
                          (7, "Correction: from day 3 my desk was C.")]:
            wiki.apply(extract(Turn(day, "user", text)))
        self.assertIsNone(wiki.read("desk", 0, 1))
        self.assertEqual(wiki.read("desk", 4, 3).value, "A")
        self.assertEqual(wiki.read("desk", 6, 3).value, "B")
        self.assertEqual(wiki.read("desk", 7, 3), Change("desk", "C", 3, 7))
        self.assertEqual(wiki.read("desk", 7, 2).value, "A")

    def test_delayed_revision_does_not_overwrite_later_change(self):
        wiki = Wiki()
        turns = [Turn(1, "user", "My desk is A."), Turn(4, "user", "I updated my desk to B."),
                 Turn(8, "user", "Correction, on day 1 my desk was C.")]
        for turn in turns:
            wiki.apply(extract(turn))
        self.assertEqual(wiki.current, rebuild(turns))
        self.assertEqual(wiki.current["desk"].value, "B")
        self.assertEqual(wiki.read("desk", 8, 1).value, "C")

    def test_cutoff_before_limit(self):
        wiki = Wiki()
        for day in range(1, 11):
            wiki.apply(Change("desk", str(day), day, day))
        self.assertIsNone(wiki.read("desk", 1, 1, "late"))
        self.assertEqual(wiki.read("desk", 1, 1).value, "1")

    def test_replay_withdrawal(self):
        wiki = Wiki()
        wiki.apply(extract(Turn(1, "user", "My desk is A.")))
        wiki.apply(extract(Turn(2, "user", "Please forget my desk.")))
        self.assertEqual(Wiki.replay(wiki.dumps(), 1).current["desk"].value, "A")
        self.assertEqual(Wiki.replay(wiki.dumps(), 2).current["desk"], Change("desk", None, 2, 2))
        self.assertIsNone(wiki.read("other", 2, 2))

    def test_invalid_source(self):
        wiki = Wiki()
        wiki.apply(Change("desk", "A", 1, 1))
        with self.assertRaises(ValueError):
            wiki.apply(Change("desk", "B", 1, 1))
        with self.assertRaises(ValueError):
            wiki.apply(Change("desk", "B", 3, 2))
