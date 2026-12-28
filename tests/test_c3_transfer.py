import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
import c3_transfer as c3


def sample(key, sid, text, question=None):
    return dict(question_id=key, question=question or key, question_type="temporal-reasoning",
                haystack_session_ids=[sid], answer_session_ids=[sid],
                haystack_sessions=[[dict(role="user", content=text)]])


class C3Tests(unittest.TestCase):
    def choose(self, candidates, n=1):
        previous = sample("old","A","old value")
        previous["haystack_session_ids"].append("B")
        previous["haystack_sessions"].append([dict(role="user", content="distractor")])
        with patch.object(c3, "GROUPS", ("temporal-reasoning",)):
            return c3.select([previous,*candidates], {"old_abs"}, n)

    def test_reject_existing_family_and_distractor_overlap(self):
        for row in [sample("old","C","new"),sample("new","B","something"),
                    sample("new","C","  Distractor  "),sample("new","C","new","OLD"),
                    sample("new_abs","C","new")]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.choose([row])

    def test_shared_distractors_measured(self):
        new = sample("new","C","unseen")
        new["haystack_session_ids"].append("B")
        new["haystack_sessions"].append([dict(role="user", content="distractor")])
        cases, overlap = self.choose([new])
        self.assertEqual([new], cases)
        self.assertEqual({"shared_ids":1,"shared_text":1}, overlap["new"])

    def test_new_evidence_cannot_be_another_distractor(self):
        x = sample("a","C","other")
        x["haystack_session_ids"].append("D")
        x["haystack_sessions"].append([dict(role="user", content="new fact")])
        with self.assertRaises(ValueError):
            self.choose([sample("b","E","new fact"),x], 2)

    def test_order_independent(self):
        candidates=[sample(str(i),str(i),str(i)) for i in range(6)]
        self.assertEqual(self.choose(candidates, 3),self.choose(candidates[::-1], 3))

    def test_neighbors_are_local_and_never_overwrite_first_ten(self):
        sessions=[0]*7+[1]*7
        ranking=[6,7,8,9,1,2,3,4,10,11,12,13,5,0]
        links=c3.c1.controls([[] for _ in sessions], sessions,"case")["adjacent"]
        self.assertNotIn(7,links[6])
        adjusted, promoted=c3.c1.promote(ranking,links)
        self.assertEqual([5],promoted)
        self.assertEqual(adjusted[:10],ranking[:10])
        self.assertEqual(sorted(adjusted), sorted(ranking))
