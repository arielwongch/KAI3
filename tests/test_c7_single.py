import unittest

from experiments.event_retrieval.SingleEventReservation import single, orders


class SingleTests(unittest.TestCase):
    def test_only_one_missing(self):
        for v in ((1.,1.), (.5,.3)):
            self.assertEqual(single([0], v, lambda _: (1,1), lambda _: 1, 2), [])

    def test_skip_large_and_keep_first_tie(self):
        scores = [(0,1), (0,.5), (0,.5)]
        self.assertEqual(single([0,2,1], (1,0), scores.__getitem__, [9,2,2].__getitem__, 2), [2])

    def test_no_overlap(self):
        self.assertEqual(single([0], (0,1), lambda _: (0,1), lambda _: 1, 1), [])

    def test_no_extra_search(self):
        full = list(range(8))
        ranked, chosen, *_ = orders("between apples and oranges", full, [{"apples"}],
                                     lambda j: {"oranges"} if j == 7 else {"apples"},
                                     lambda _: 1, 3, lambda _: self.fail("extra query"))
        self.assertEqual(ranked["one6"], full)
        self.assertEqual(chosen["one12"], [7])
        self.assertEqual(ranked["one12"], [7] + full[:-1])
