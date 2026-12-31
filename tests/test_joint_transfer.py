import unittest

from test_independent_transfer import example
from experiments.transfer.JointTransfer import GROUPS, select
from experiments.transfer.JointTransferAudit import classify


def sample(key, group=0):
    return dict(example(key, key), question_type=GROUPS[group])


class JointTransferTests(unittest.TestCase):
    def test_balance_and_order(self):
        data = [sample(str(i), i%2) for i in range(10)]
        keys = [s["question_id"] for s in select(data, [], 2)]
        self.assertEqual(keys, [s["question_id"] for s in select(data[::-1], [], 2)])
        for group in GROUPS:
            self.assertEqual(sum(s["question_type"] == group for s in select(data, [], 2)), 2)

    def test_old_family_shared_text_and_question(self):
        old = sample("old")
        same = dict(sample("duplicate"), haystack_sessions=old["haystack_sessions"])
        repeat = dict(sample("repeat", 1), question="old")
        data = [old, same, repeat, sample("fresh_abs"), sample("a"), sample("b", 1)]
        self.assertEqual({s["question_id"] for s in select(data, ["old_abs"], 1)}, {"a", "b"})

    def test_disjoint_across_groups(self):
        a, b = sample("a"), sample("b", 1)
        b["haystack_session_ids"][0] = a["answer_session_ids"][0]
        with self.assertRaises(ValueError):
            select([a, b], [], 1)

    def test_single_answer_session_eligible(self):
        a = sample("a")
        a["answer_session_ids"] = a["answer_session_ids"][:1]
        self.assertEqual(len(select([a, sample("b", 1)], [], 1)), 2)

    def test_failure_stage(self):
        d = dict(gain=0, unoffered=1, best_complete=0)
        self.assertEqual(classify(d, 1), "retrieval")
        self.assertEqual(classify(d, 0), "proposal")
        d.update(unoffered=0)
        self.assertEqual(classify(d, 0), "constraints")
        d.update(best_complete=1)
        self.assertEqual(classify(d, 0), "ranking")
        d.update(gain=1)
        self.assertEqual(classify(d, 0), "complete")
