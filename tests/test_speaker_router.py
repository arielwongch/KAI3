import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from speaker_router import route
from speaker_followup import followup
from speaker_route_eval import compare


class SpeakerRouterTests(unittest.TestCase):
    def test_explicit_recall(self):
        for text in ("Which books did you recommend?", "You’ve previously suggested a hike. Where?",
                     "What was your earlier advice on skiing?", "Repeat the previous answer."):
            self.assertEqual(route(text)[0], "pair_keyword")

    def test_personal_and_new_requests(self):
        for text in ("Which book did I recommend?", "Can you suggest a new activity?",
                     "When did I move?", "What did I tell you about my job?"):
            self.assertEqual(route(text)[0], "user_first")

    def test_exploratory_rule_separate(self):
        q = "In our previous chat, remind me which trail was open."
        self.assertEqual(route(q)[0], "user_first")
        self.assertEqual(followup(q), ("pair_keyword", "shared_context"))
        self.assertEqual(followup("In our previous chat, remind me which trail I liked.")[0], "user_first")
        self.assertEqual(followup("Remind me which trail was open.")[0], "user_first")

    def test_replay_uses_the_chosen_context(self):
        cases = [dict(key="q", kind="example", mode=m, required="1", found=str(hit),
                      complete=str(hit), recovered=str(hit), evicted="0", reader="500",
                      incoming="50", context=m) for m, hit in
                 (("prior", 0), ("user_first", 0), ("pair_keyword", 1))]
        marks = [dict(key="q", speaker="assistant", prior="0", pair_keyword="1", user_first="0")]
        routes = {"q": dict(route="pair_keyword", reason="past_question")}
        result = compare("stress", cases, marks, routes)
        self.assertEqual(result[-1]["context"], "pair_keyword")
        self.assertEqual(result[-1]["assistant_recovered"], 1)
        self.assertEqual(result[1]["assistant_recovered"], 0)
