"""Offline state-transition coverage for compaction's bounded retry machine."""
from copy import deepcopy
from itertools import product
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, 'src')
import Compaction as C
from Diagnostics import memory_request_options, memory_response
from MemoryEntry import MemoryEntry
from benchmark_helpers import FakeTokenizer


class CompactionFlowAuditTests(unittest.TestCase):
    def test_retry_sequences_preserve_transaction_invariants_in_all_write_paths(self):
        # Cover every rejection sequence up to the three-request ceiling. A
        # success after each prefix tests both recovery and premature stopping.
        checked = 0
        for size in range(4):
            for prefix in product(('oversize', 'length', 'empty'), repeat=size):
                outcomes = prefix + ('success',)
                expected_calls = non_budget = oversized = 0
                accepted = False
                for outcome in outcomes:
                    if expected_calls == 3 or non_budget == 3 or oversized == 2:
                        break
                    expected_calls += 1
                    if outcome == 'success':
                        accepted = True
                        break
                    non_budget += outcome != 'oversize'
                    oversized += outcome == 'oversize'
                for mode in ('manual', 'threshold', 'oversized_append'):
                    with self.subTest(prefix=prefix, mode=mode):
                        iterator = iter(outcomes)
                        calls = []
                        def generate(system, user):
                            outcome = next(iterator)
                            calls.append((outcome, memory_request_options.get()['max_tokens']))
                            memory_response.set(dict(finish_reason='length' if outcome == 'length' else 'stop'))
                            return dict(oversize='x'*110, length='partial', empty='', success='short')[outcome], 0, 7
                        module = C.Compaction(tokenizer=FakeTokenizer(), compressor=generate,
                            compaction_mode='one_shot' if mode == 'manual' else 'repeated',
                            compaction_trigger_tokens=50 if mode == 'oversized_append' else 250)
                        if mode != 'oversized_append':
                            module.write(MemoryEntry('a'*200))
                        before = module.inspect()
                        request_token = memory_request_options.set(dict(max_tokens=7))
                        response_token = memory_response.set(dict(finish_reason='outer'))
                        try:
                            def execute():
                                if mode == 'manual':
                                    module.compact()
                                else:
                                    module.write(MemoryEntry('b'*(200 if mode == 'oversized_append' else 100)))
                            if accepted:
                                execute()
                            else:
                                with self.assertRaises(ValueError):
                                    execute()
                            self.assertEqual(memory_request_options.get(), dict(max_tokens=7))
                            self.assertEqual(memory_response.get(), dict(finish_reason='outer'))
                        finally:
                            memory_request_options.reset(request_token)
                            memory_response.reset(response_token)
                        self.assertEqual(len(calls), expected_calls)
                        self.assertTrue(all(cap <= 16384 for _, cap in calls))
                        self.assertEqual(module.depth, int(accepted))
                        self.assertTrue(all(e['committed'] == accepted for e in module.events))
                        if accepted:
                            self.assertEqual(module.retrieve()[0].text, 'short')
                            self.assertLessEqual(module.events[-1]['after_tokens'],
                                                 module.events[-1]['acceptance_limit_tokens'])
                        else:
                            self.assertEqual(module.inspect()['entries'], before['entries'])
                            self.assertEqual(module.inspect()['config'], before['config'])
                        checked += 1
        self.assertEqual(checked, 120)

    def test_failed_legacy_restore_does_not_change_tokenizer_or_active_state(self):
        provider, legacy = FakeTokenizer(), FakeTokenizer()
        provider.identity = dict(id='deepseek-flash', revision='provider')
        legacy.identity = dict(id='sentence-transformers/all-MiniLM-L6-v2',
                               revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41')
        original = C.Compaction(tokenizer=legacy)
        original.write(MemoryEntry('legacy memory'))
        for damage in ('options', 'count', 'events'):
            with self.subTest(damage=damage):
                target = C.Compaction(tokenizer=provider)
                target.write(MemoryEntry('existing memory'))
                before = target.inspect()
                artifact = deepcopy(original.export_state())
                if damage == 'options':
                    artifact['state']['config']['retain_percent'] = 75
                elif damage == 'count':
                    artifact['state']['config']['active_tokens'] += 1
                else:
                    artifact['state']['compaction_events'] = [dict(status='unknown')]
                artifact['sha256'] = C.digest(artifact['state'])
                with patch('MemoryContext.get_benchmark_tokenizer', return_value=legacy):
                    with self.assertRaises(ValueError):
                        target.restore_state(artifact)
                self.assertIs(target.tokenizer, provider)
                self.assertEqual(target.inspect(), before)


if __name__ == '__main__':
    unittest.main()
