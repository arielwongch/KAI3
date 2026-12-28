"""Unit tests for the isolated C4 calendar policy."""
from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from c4_calendar import MODES, intent, parse_day, reorder


class CalendarTest(unittest.TestCase):
    now = date(2024,3,1)

    def test_date_and_leap_month(self):
        self.assertEqual(parse_day("2023/05/30 (Tue) 23:40"), date(2023,5,30))
        self.assertEqual(intent("last month", self.now), ("window", (date(2024,2,1),date(2024,2,29))))
        self.assertEqual(intent("in April", self.now)[1][0], date(2023,4,1))
        self.assertEqual(intent("May I ask?", self.now), ("none",None))

    def test_calendar_bounds(self):
        self.assertEqual(intent("last week", self.now)[1], (date(2024,2,19),date(2024,2,25)))
        day = date(2024,2,29)
        for q in ("yesterday", "2024-02-29", "2024/02/29"):
            self.assertEqual(intent(q, self.now), ("window",(day,day)))

    def test_diversity_prefers_unseen_days_and_keeps_order(self):
        days = [1,1,2,2,3,4]
        self.assertEqual(reorder(range(6), [0], days, ("spread",None), "combined"), [2,4,5,3,1])
        self.assertEqual(reorder(range(6), [0], days, ("none",None), "combined"), [1,2,3,4,5])

    def test_recency_is_bounded(self):
        days = list(range(10))
        result = reorder(range(10), [1], days, ("recent",None), "combined")
        self.assertEqual(result, [6,5,4,3,2,0,9,8,7])

    def test_date_window_is_inclusive(self):
        days = [1,2,3,4,5]
        order = reorder(range(5), [], days, ("window",(3,4)), "calendar")
        self.assertEqual(order, [2,3,0,1,4])

    def test_permutation_and_empty(self):
        for mode in MODES[1:]:
            self.assertEqual(reorder([],[],[],("none",None),mode), [])
            self.assertEqual(sorted(reorder(range(10),[0,5],list(range(10)),("spread",None),mode)),
                             [1,2,3,4,6,7,8,9])
        with self.assertRaises(ValueError):
            reorder([],[],[],("none",None),"invalid")
