import unittest
from types import SimpleNamespace

from experiments.evidence_selection.ComplementaryPairs import pair_bonus, select
from unittest.mock import patch


class ComplementTests(unittest.TestCase):
    def setUp(self):
        self.sessions = dict(a=1,b=1,c=2,d=3)
        self.gains = dict(a=4.,b=3.,c=2.,d=1.)

    def reward(self, ids, initial=()):
        return pair_bonus(ids, self.gains, self.sessions, initial)

    def test_requires_two_distinct_sessions(self):
        for ids in ("","a","ab"):
            self.assertEqual(self.reward(ids), 0.)

    def test_weaker_gain_sets_pair_value(self):
        self.assertEqual(self.reward("ac"), .5)
        self.assertEqual(self.reward("da"), .25)

    def test_only_best_pair_counts(self):
        self.assertEqual(self.reward("acd"), .5)
        self.assertEqual(self.reward("dca"), .5)

    def test_initial_session_cannot_earn_novelty(self):
        self.assertEqual(self.reward("ac", {1}), 0.)
        self.assertEqual(self.reward("acd", {1}), .25)

    @patch("experiments.evidence_selection.ComplementaryPairs.search.choose")
    def test_fixed_starting_sessions_despite_eviction(self, choose):
        choose.side_effect = lambda options, entries, tok, score: (max(options,key=score),1)
        options = [dict(added="ab",net=3.,victim=None),dict(added="ac",net=2.9,victim=1)]
        decisions = select(options,[],None,dict.fromkeys("abc",0.),self.sessions,{1})
        self.assertEqual(decisions["control"]["added"], "ab")
        self.assertEqual(decisions["novel"]["added"], "ab")
        self.assertEqual(decisions["distinct"]["added"], "ac")
