import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from speaker_ranking import speaker_scores


def pair(*roles):
    return [SimpleNamespace(metadata={"speaker": s}) for s in roles]


class SpeakerRankingTests(unittest.TestCase):
    def test_roles_not_position(self):
        pairs = [pair("assistant", "user"), pair("user", "assistant")]
        turns = {"0.0": 4, "0.1": -3, "1.0": -2, "1.1": 5}
        args = ([0, 1], pairs, {0: 1, 1: 2}, turns)
        self.assertEqual(speaker_scores(*args, "user"), {0: -3, 1: -2})
        self.assertEqual(speaker_scores(*args, "assistant"), {0: 4, 1: 5})

    def test_singleton_and_missing_role_use_whole(self):
        pairs = [pair("user"), pair("assistant"), pair("assistant", "assistant")]
        whole = {0: 5, 1: -3, 2: 9}
        self.assertEqual(speaker_scores([0, 1, 2], pairs, whole, {}, "user"), whole)

    def test_same_speaker_keeps_stronger_score(self):
        pairs = [pair("user", "user")]
        result = speaker_scores([0], pairs, {0: 1}, {"0.0": -2, "0.1": -1}, "user")
        self.assertEqual(result, {0: -1})

    def test_missing_logit_does_not_silently_fall_back(self):
        with self.assertRaises(KeyError):
            speaker_scores([0], [pair("user", "assistant")], {0: 1}, {}, "user")
