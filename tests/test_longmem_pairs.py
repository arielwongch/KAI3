"""Offline checks of the A4 adapter and analysis."""
import sys
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
import longmem_pairs as experiment
from compare_longmem import marked_ids, paired


class Fake:
    identity = {"fixture": True}
    count = staticmethod(len)

    def chunks(self, t):
        return [t]

    def embed(self, texts):
        return [[1., 1.] for _ in texts]


class PairTransferTests(unittest.TestCase):
    def setUp(self):
        self.sample = dict(question_id="sample", question="lost key", answer="hidden",
                           answer_session_ids=["same"], haystack_session_ids=["same","same"],
                           haystack_dates=["Monday","Tuesday"], haystack_sessions=[
                               [dict(role="user", content="one")],
                               [dict(role="assistant",content="two"),
                                dict(role="user",content="three",has_answer=True)]])
        self.ref = {"cases":[{"history_sha256":"id"}]}

    def test_duplicate_session_ids_and_order(self):
        original = experiment.DialogueArchive
        with TemporaryDirectory() as tmp, patch.object(experiment, "OUT", Path(tmp)), patch.object(
                experiment, "DialogueArchive",
                side_effect=lambda entries, tok, width: original(entries,tok,width,Fake())):
            frozen = experiment.build(self.sample,self.ref,Fake(),0)
            self.assertEqual(frozen["pairs"],2)
            self.assertEqual([r["cap"] for r in frozen["rows"]],[3200,6000])
            for row in frozen["rows"]:
                records = experiment.validate(self.sample,row,Fake())
                self.assertEqual([r["metadata"]["session_index"] for r in records],[0,1,1])
                self.assertNotIn("hidden",row["text"])
                self.assertNotIn("has_answer",row["text"])
            with self.assertRaises(AssertionError):
                experiment.validate(self.sample,dict(row, text="tampered"))

    def test_annotation_is_not_a_search_key(self):
        changed = deepcopy(self.sample)
        changed["haystack_sessions"][1][1]["has_answer"] = False
        self.assertEqual(list(experiment.lm.history_entries(changed)),
                         list(experiment.lm.history_entries(self.sample)))
        self.assertEqual(marked_ids(self.sample),{"session:1:same:message:1"})
        self.assertFalse(marked_ids(changed))

    def test_paired_direction_and_no_disagreements(self):
        self.assertEqual(paired([1,1,0],[0,0,0]),dict(wins=2,losses=0,ties=1,exact_two_sided_p=.5))
        self.assertEqual(paired([1],[1])["exact_two_sided_p"],1)


if __name__ == "__main__":
    unittest.main()
