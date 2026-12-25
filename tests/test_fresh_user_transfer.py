import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from fresh_user_transfer import select
from fresh_recovery_stress import relocate
from fresh_user_audit import shared_sessions, summarize


def sample(key, sid=None, text=None, kind="single-session-user"):
    sid = sid or key
    return dict(question_id=key, question_type=kind, question=key,
                answer_session_ids=[sid], haystack_session_ids=[sid],
                haystack_sessions=[[dict(role="user", content=text or key)]])


class FreshTransferTests(unittest.TestCase):
    def test_exclude_previous_and_reserve_abstentions(self):
        samples = [sample("old"), sample("old_abs"), sample("repeated", "old"),
                   sample("new_abs"), sample("new"), sample("fresh")]
        self.assertEqual(select(samples, ["old_abs"], {"single-session-user": 1}),
                         (["fresh"], ["new_abs"], []))

    def test_deterministic_assistant_reserve(self):
        samples = [sample(k, kind="single-session-assistant") for k in "abc"]
        quota = {"single-session-assistant": 1}
        keys, reserved, extra = select(samples, [], quota)
        self.assertEqual((keys, reserved, extra), select(samples[::-1], [], quota))
        self.assertEqual(len(extra), 2)
        self.assertEqual(set(keys + extra), set("abc"))

    def test_shortfall_is_explicit(self):
        with self.assertRaises(ValueError):
            select([sample("a")], [], {"single-session-user": 2})

    def test_content_duplicates_across_session_ids(self):
        samples = [sample("a"), sample("b", text="a"), sample("c")]
        manifest = dict(excluded=["c"], selected=["b", "a"])
        self.assertEqual(shared_sessions(samples, manifest), {"a"})
        samples.append(sample("old", text="a"))
        manifest["excluded"].append("old")
        with self.assertRaises(AssertionError):
            shared_sessions(samples, manifest)

    def test_summary_only_counts_requested_method(self):
        r = dict(mode="control", required=2, found=1, complete=0, gained=0, lost=0,
                 recovered=1, evicted=0, incoming=100, reader=3100)
        summary = summarize([r, dict(r, mode="other", found=2)], "all", "control")
        self.assertEqual((summary["n"], summary["found"], summary["mean_reader"]), (1, 1, 3100))
    def test_relocation_moves_only_lead(self):
        original, pool = [5, 1, 3], [2, 4]
        self.assertEqual(relocate(original, pool), ([1, 3], [2, 4, 5]))
        self.assertEqual((original, pool), ([5, 1, 3], [2, 4]))
        with self.assertRaises(ValueError):
            relocate(original, [1])
        with self.assertRaises(ValueError):
            relocate([5], pool)
