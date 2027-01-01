import unittest
from types import SimpleNamespace

from experiments.packing import TargetedQualifier as target


def pair(i, speaker, body):
    return [SimpleNamespace(text=f"[May 2026] {speaker}: {body}",
                            metadata=dict(speaker=speaker, session=1, dialogue_id=str(i)))]


class TargetedQualifierTests(unittest.TestCase):
    def select(self, question, predecessor="Yesterday?", reply="Yes, the concerts."):
        pairs = [pair(1, "Alice", predecessor), pair(2, "Robin", reply)]
        return target.relevant(question, pairs, target.q.boundaries(pairs, [1, 0]))

    def test_time_and_topic_required(self):
        self.assertTrue(self.select("When did Alice see the concert?"))
        self.assertFalse(self.select("Did Alice see the concert?"))
        self.assertFalse(self.select("When did Alice travel?", reply="Ask Robin or Alice."))
        self.assertFalse(self.select("When did Alice travel?", reply="Yes.\nImage caption: travel"))
        self.assertFalse(self.select("When did Alice see the concert?", "Really?"))

    def test_stage_specificity(self):
        question = "Which concerts did Alice attend as a child?"
        self.assertFalse(self.select(question))
        self.assertTrue(self.select(question, "Growing up?"))

    def test_filter_before_cutoff(self):
        pairs = [pair(i, "Robin" if i % 2 else "Alice",
                      "Yesterday concert" if i == 4 else "Yesterday")
                 for i in range(16)]
        ranking = list(range(1, 16, 2)) + list(range(0, 16, 2))
        cues = target.q.boundaries(pairs, ranking)
        filtered = target.relevant("When was the concert?", pairs, cues)
        order, chosen = target.q.reserve(ranking, filtered, set())
        self.assertEqual(chosen, [4])
        self.assertEqual(order[:9], ranking[:8] + [4])
