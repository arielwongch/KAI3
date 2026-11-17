"""Offline cohort quota, identity and determinism checks."""
from copy import deepcopy
from collections import Counter
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.prepare_longmemeval_baseline import select
from LongMemEval import TYPES


def dataset():
    rows = []
    for kind in TYPES:
        for i in range(24):
            abstention = i < 4 and kind not in ('single-session-assistant', 'single-session-preference')
            rows.append(dict(question_id=kind + str(i) + ('_abs' if abstention else ''),
                question_type=kind, question='q', question_date='2025-01-01', answer='a',
                haystack_session_ids=['s'], haystack_dates=['2024-01-01'], answer_session_ids=['s'],
                haystack_sessions=[[dict(role='user', content='x' * (i + 1))]]))
    return rows


class BaselineTests(unittest.TestCase):
    def test_balanced_fifty_preserves_required_ids_and_input(self):
        data = dataset()
        required = [c['question_id'] for c in data[:24] if '_abs' not in c['question_id']][:6]
        original = deepcopy(data)
        chosen = select(data, 50, required)
        self.assertEqual(data, original)
        self.assertEqual(chosen, select(data, 50, required))
        self.assertEqual(len(chosen), 50)
        self.assertTrue(set(required) <= {c['question_id'] for c in chosen})
        self.assertEqual(sum('_abs' in c['question_id'] for c in chosen), 8)
        self.assertEqual(Counter(c['question_type'] for c in chosen),
            {kind: 9 if kind in TYPES[:2] else 8 for kind in TYPES})

    def test_hundred_quotas_and_original_order(self):
        data = dataset()
        chosen = select(data)
        self.assertEqual(len(chosen), 100)
        self.assertEqual(sum('_abs' in c['question_id'] for c in chosen), 12)
        ids = {c['question_id'] for c in chosen}
        self.assertEqual(chosen, [c for c in data if c['question_id'] in ids])

    def test_invalid_required_ids_or_excess_quota_fail(self):
        data = dataset()
        for required in (['unknown'], [data[0]['question_id']] * 2,
                         [c['question_id'] for c in data[:4]]):
            with self.subTest(required=required), self.assertRaises(ValueError):
                select(data, 50, required)
        with self.assertRaises(ValueError):
            select(data, 25)


if __name__ == '__main__':
    unittest.main()
