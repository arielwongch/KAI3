import unittest

from experiments.event_retrieval.EventPacking import orders


class PackingTests(unittest.TestCase):
    def run_case(self, prefix, query="How long between hiking and sailing?", cap=5):
        docs = ["hiking", "hiking", "sailing", "sailing", "unused", "unused", "hiking sailing"]
        self.calls = []

        def search(event):
            self.calls.append(event)
            return [6, 1]

        return orders(query, list(range(6)), prefix, lambda i: set(docs[i].split()),
                      [4, 2, 3, 3, 6, 6, 1].__getitem__, cap, search)

    def test_affordable_complements_only(self):
        out, choices, *_ = self.run_case([])
        self.assertEqual(choices["pack"], [1, 2])
        self.assertEqual(out["pack"], [1, 2, 0, 3, 4, 5])
        self.assertEqual(out["pack"], out["target"])
        self.assertEqual(self.calls, [])

    def test_only_missing_right_event(self):
        out, choices, visible, missing, added = self.run_case([{"hiking"}])
        self.assertEqual((visible, missing, added), ((1., 0.), 1, [6]))
        self.assertEqual(self.calls, ["sailing"])
        self.assertEqual(choices["target"], [0, 6])
        self.assertNotIn(6, out["pack"])
        self.assertEqual(out["target"].count(6), 1)

    def test_only_missing_left_event(self):
        _, choices, _, missing, _ = self.run_case([{"sailing"}])
        self.assertEqual((missing, self.calls), (0, ["hiking"]))
        self.assertEqual(choices["target"], choices["pack"])

    def test_both_visible(self):
        self.run_case([{"hiking"}, {"sailing"}])
        self.assertEqual(self.calls, [])

    def test_fallback_when_no_split(self):
        out, *_ = self.run_case([], "When was hiking?")
        self.assertEqual(out["always"], out["target"])
        self.assertEqual(self.calls, [])

    def test_no_feasible_assignment(self):
        out, choices, *_ = self.run_case([], cap=4)
        self.assertFalse(choices["pack"])
        self.assertEqual(out["pack"], out["always"])

    def test_cannot_use_same_pair_twice(self):
        out, choices, *_ = orders("Which came first, hiking or sailing?", [1, 2], [],
                                  lambda i: {"hiking", "sailing"} if i==1 else set(),
                                  lambda _: 1, 2, self.fail)
        self.assertEqual(choices["pack"], [])
        self.assertEqual(out["pack"], out["always"])
