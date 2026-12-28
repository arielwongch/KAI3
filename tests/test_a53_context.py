import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from a53_context import proposals, slates


def pairs(sessions):
    return [[SimpleNamespace(metadata=dict(session_index=s, speaker=role, dialogue_id=2*i+j))
             for j,role in enumerate(("user","assistant"))] for i,s in enumerate(sessions)]


class ContextKeyTests(unittest.TestCase):
    def test_only_unseen_user_turns_within_anchor_session(self):
        self.assertEqual(proposals(pairs([1,1,2,2]),{0:3.}), {2:(2.5,0,1)})

    def test_distance_can_overcome_anchor_advantage(self):
        keys = proposals(pairs([1]*5),{0:5.,4:4.5})
        self.assertEqual(keys[6], (4.,4,1))
        self.assertEqual(keys[4], (4.,0,2))

    def test_chronology_breaks_ties(self):
        keys = proposals(pairs([1]*5),{4:4.,0:4.})
        self.assertEqual(list(keys), [2,6,4])
        self.assertEqual(keys[4], (3.,0,2))

    def test_no_anchors(self):
        self.assertEqual(proposals(pairs([1,2,3]), {}), {})

    def test_blend_propagates_only_half_the_gap(self):
        scores = {i:10-i for i in range(10)}
        offers = slates(scores, {12:10.,13:4.5}, {12:0.,13:2.})
        self.assertEqual(offers["mixed"], offers["raw"])
        self.assertEqual(offers["blend"][12], 5.)
        self.assertNotIn(13, offers["blend"])
        self.assertEqual(offers["anchor"][12], 10.)
        self.assertIn(13, offers["anchor"])
        self.assertTrue(all(len(offer)==8 for offer in offers.values()))

    def test_reject_reused_message(self):
        with self.assertRaises(AssertionError):
            slates(dict.fromkeys(range(10),1.), {0:7.}, {0:9.})
