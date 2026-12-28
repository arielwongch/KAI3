import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from b2_wiki import Change, Turn
from b3_updates import extract, read


class ChangeTests(unittest.TestCase):
    def parse(self, text, mode="guarded", role="user"):
        return extract(Turn(8,role,text), ["cafe","library"], mode)

    def test_multiple_changes_one_source(self):
        changes = self.parse("My cafe is Alder and my library is West. My cafe is Elm.")
        self.assertEqual(changes,[Change("cafe","Alder",8,8),Change("library","West",8,8),
                                  Change("cafe","Elm",8,8)])
        self.assertEqual(read(changes,"cafe",8,8),changes[2])

    def test_report_and_effective_date(self):
        changes = self.parse("Correction, my cafe was Station since day 4.")
        self.assertEqual(changes,[Change("cafe","Station",4,8)])
        self.assertIsNone(read(changes,"cafe",7,7))
        self.assertIsNone(read(changes,"cafe",8,3))
        self.assertEqual(read(changes,"cafe",8,4),changes[0])

    def test_controls(self):
        for text in ("Never remove my cafe.", "Maybe my cafe is Elm.", "My cafe is not Elm.",
                     "My cafe is Elm?", "On day 10 my library is Birch.", "My station is Kings."):
            self.assertEqual(self.parse(text),[])
        self.assertEqual(self.parse("My cafe is Elm.",role="assistant"),[])
        self.assertTrue(self.parse("Maybe my cafe is Elm.",mode="wide"))

    def test_withdrawal_restored(self):
        journal = [Change("cafe","Elm",3,3),*self.parse("I no longer have a cafe."),
                   Change("cafe","Elm",9,9)]
        self.assertEqual(read(journal,"cafe",8,8),Change("cafe",None,8,8))
        self.assertEqual(read(journal,"cafe",9,9),Change("cafe","Elm",9,9))

    def test_late_correction_preserves_later_event(self):
        journal = [Change("cafe","First",1,1),Change("cafe","Second",6,6),
                   *self.parse("Actually, as of day 1 my cafe was Early.")]
        self.assertEqual(read(journal,"cafe",8,5),Change("cafe","Early",1,8))
        self.assertEqual(read(journal,"cafe",8,8),Change("cafe","Second",6,6))

    def test_known_limits(self):
        self.assertEqual(self.parse("My cafe should be Elm."),[])
        self.assertEqual(self.parse("My cafe should be Elm.",mode="wide"),[Change("cafe","Elm",8,8)])
        self.assertEqual(self.parse("Strike my cafe off the list."),[])
        with self.assertRaises(ValueError):
            self.parse("My cafe is Elm.",mode="typo")
