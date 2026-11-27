"""Offline compaction contracts: budgets, rollback, lineage, chat, and frozen QA."""
import json
import os
import sys
import threading
import unittest
from copy import deepcopy
from unittest.mock import Mock, patch

os.environ.setdefault('DEEPSEEK_API_KEY', 'test-only')
sys.path.insert(0, 'src')
import app
import Benchmark
import Compaction as compact_module
import ReAct
from Compaction import Compaction, validate_options
from Diagnostics import collector, memory_response
from MemoryContext import build_memory_context
from MemoryEntry import MemoryEntry
from MemoryFactory import MemoryFactory
from RequestPolicy import cancel_event, RequestCancelled, CheckpointError
from ResultAnalysis import enrich_report
from benchmark_helpers import FakeTokenizer
from test_controlled_comparison import dataset
from test_memory_integration import FakeOpenAIClient
from test_binary_benchmark import judgment


def response(text='Alice: cat', usage=7):
    return text, 0, usage


class CompactionTests(unittest.TestCase):
    def make(self, text='a'*100, **options):
        module = Compaction(tokenizer=FakeTokenizer(), compressor=Mock(return_value=response()), **options)
        if text:
            module.write(MemoryEntry(text, {'dialogue_id': 'D1:1'}))
        return module

    def test_provider_tokenizer_counts_with_pinned_deepseek_artifact(self):
        from unittest.mock import Mock, patch
        tokenizer = Mock()
        tokenizer.backend_tokenizer.to_str.return_value = 'pinned tokenizer artifact'
        tokenizer.encode.return_value = [1, 2, 3]
        with patch('transformers.AutoTokenizer.from_pretrained', return_value=tokenizer) as load:
            provider = compact_module.ProviderTokenizer()
        load.assert_called_once_with(compact_module.PROVIDER_TOKENIZER_MODEL,
                                     revision=compact_module.PROVIDER_TOKENIZER_REVISION)
        self.assertEqual(provider.count('memory'), 3)
        tokenizer.encode.assert_called_once_with('memory', add_special_tokens=False,
                                                 truncation=False, verbose=False)
        self.assertTrue(provider.identity['exact_provider_tokens'])

    def test_variable_percentage_rounding_framing_unicode_and_no_query(self):
        module = self.make('Alice: 香港 123\n' * 10, retain_percent=33.3)
        before = module.inspect()['config']['active_tokens']
        module.write(MemoryEntry('Bob: tomorrow', {'dialogue_id': 'D1:2'}))
        before += 2 + len('Bob: tomorrow')
        event = module.compact()
        self.assertEqual(event['target_tokens'], int(before * .333))
        self.assertLessEqual(event['after_tokens'], event['target_tokens'])
        packed = build_memory_context(module, 'SECRET QUESTION', 2000, FakeTokenizer())
        self.assertEqual(packed['text'], 'Alice: cat')
        self.assertNotIn('SECRET QUESTION', module.compressor.call_args.args[1])
        self.assertEqual(module.retrieve()[0].metadata['source_ids'], ['D1:1', 'D1:2'])
        self.assertTrue(module.retrieve()[0].metadata['lineage_only'])
        self.assertTrue(event['committed'])

    def test_one_hundred_and_empty_are_noops(self):
        for text in ('', 'same raw memory'):
            module = self.make(text, retain_percent=100)
            before = module.retrieve()
            self.assertEqual(module.compact()['status'], 'noop')
            self.assertEqual(module.retrieve(), before)
            module.compressor.assert_not_called()

    def test_reject_invalid_controls_and_inapplicable_settings(self):
        for value in (True, False, 0, -1, 101, '50', float('nan'), float('inf')):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_options({'retain_percent': value})
        for options in ({'compaction_mode': 'other'}, {'compaction_trigger_tokens': True},
                        {'compaction_source_entries': 0}, {'compaction_mode': 'repeated', 'compaction_source_entries': 5}):
            with self.assertRaises(ValueError):
                self.make(**options)
        with self.assertRaises(ValueError):
            MemoryFactory.create_memory_module('sliding_window', retain_percent=50)
        with self.assertRaises(ValueError):
            Benchmark.options_for(dataset(), {'module': 'summarization', 'retain_percent': 50})
        with self.assertRaises(ValueError):
            Benchmark.options_for(dataset(), {'module': 'compaction', 'retrieval_k': 1})

    def test_overbudget_regenerates_and_accounts_for_both_attempts(self):
        module = self.make()
        module.compressor.side_effect = [response('x'*60), response('short')]
        metrics = dict(memory_llm_calls=0, memory_tokens=0)
        token = collector.set(metrics)
        try:
            event = module.compact()
        finally:
            collector.reset(token)
        self.assertEqual(metrics['memory_llm_calls'], 2)
        self.assertEqual(metrics['memory_tokens'], 14)
        self.assertEqual([a['status'] for a in event['attempts']], ['invalid', 'accepted'])
        self.assertTrue(metrics['compaction_events'][0]['committed'])
        self.assertEqual(module.compressor.call_args.args[1],
                         'ORIGINAL CONVERSATION:\n' + 'a'*100 +
                         '\n\nPREVIOUS COMPLETE DRAFT TO REVISE:\n' + 'x'*60)

    def test_terminal_failure_preserves_active_state_and_unknown_usage(self):
        cases = (
            ([response(''), response(None), response('')], 3),
            ([response('x'*90)]*5, 2),
            ([RuntimeError('network')], 1),
        )
        for outputs, expected_calls in cases:
            module = self.make()
            module.compressor.side_effect = outputs
            before = module.retrieve()
            metrics = dict(memory_llm_calls=0, memory_tokens=0)
            token = collector.set(metrics)
            try:
                with self.assertRaises((ValueError, RuntimeError)):
                    module.compact()
            finally:
                collector.reset(token)
            self.assertEqual(module.retrieve(), before)
            self.assertEqual(module.depth, 0)
            self.assertFalse(module.events[-1]['committed'])
            if isinstance(outputs[0], Exception):
                self.assertIsNone(metrics['memory_tokens'])
            self.assertEqual(module.compressor.call_count, expected_calls)

    def test_measured_overshoot_recovery_on_third_attempt_repairs_complete_drafts(self):
        # Keep third-attempt recovery covered with two outputs beyond tolerance.
        module = self.make('a'*6357, retain_percent=75)
        module.compressor.side_effect = [response('x'*5500), response('y'*5250), response('z'*4000)]
        metrics = dict(memory_llm_calls=0, memory_tokens=0)
        token = collector.set(metrics)
        try:
            event = module.compact()
        finally:
            collector.reset(token)
        self.assertEqual(event['target_tokens'], 4767)
        self.assertEqual(event['max_attempts'], 3)
        self.assertEqual([a['status'] for a in event['attempts']], ['invalid', 'invalid', 'accepted'])
        budgets = [a['requested_tokens'] for a in event['attempts']]
        self.assertEqual(budgets, [2145, 1673, 1066])
        calls = module.compressor.call_args_list
        for call, attempt in zip(calls, event['attempts']):
            self.assertIn(f"at most {attempt['requested_tokens']:,} tokens", call.args[0])
            self.assertNotIn('benchmark tokens', call.args[0])
            self.assertEqual(attempt['max_output_tokens'], min(
                compact_module.MAX_COMPACTION_OUTPUT_TOKENS,
                event['acceptance_limit_tokens'] + compact_module.COMPACTION_REASONING_RESERVE_TOKENS))
        original = 'ORIGINAL CONVERSATION:\n' + 'a'*6357
        self.assertEqual(calls[0].args[1], original)
        self.assertEqual(calls[1].args[1], original + '\n\nPREVIOUS COMPLETE DRAFT TO REVISE:\n' + 'x'*5500)
        self.assertEqual(calls[2].args[1], original + '\n\nPREVIOUS COMPLETE DRAFT TO REVISE:\n' + 'y'*5250)
        self.assertIn('The draft measures 5500 tokens.', calls[1].args[0])
        self.assertIn('3827 tokens (69.6%)', calls[1].args[0])
        self.assertIn('4184 tokens (79.7%)', calls[2].args[0])
        self.assertEqual(event['attempts'][1]['input_candidate_artifact'], event['attempts'][0]['candidate_artifact'])
        self.assertEqual(metrics['memory_llm_calls'], 3)
        self.assertEqual(metrics['memory_tokens'], 21)
        self.assertEqual(module.depth, 1)
        self.assertTrue(event['committed'])

    def test_growing_repair_stops_without_spending_on_third_attempt(self):
        module = self.make('a'*200)
        module.compressor.side_effect = [response('x'*111), response('y'*130), response('good')]
        before = module.inspect()
        with self.assertRaisesRegex(ValueError, 'insufficient_progress'):
            module.compact()
        event = module.events[-1]
        self.assertEqual(module.compressor.call_count, 2)
        self.assertEqual(event['attempts'][1]['input_candidate_artifact'], event['attempts'][0]['candidate_artifact'])
        self.assertEqual(event['attempts'][1]['improvement_tokens'], -19)
        self.assertEqual(event['stop_reason'], 'insufficient_progress')
        self.assertEqual(module.inspect()['entries'], before['entries'])
        self.assertFalse(event['committed'])

    def test_recorded_stalled_repairs_stop_after_two_calls_and_preserve_usage(self):
        # Exercise stalled repairs above the current allowance across five source sizes.
        for source, first, repair in ((9957, 8259, 8241), (9365, 7780, 7774),
                                     (9690, 7818, 7816), (9455, 8231, 8230), (9997, 8130, 8132)):
            with self.subTest(source=source):
                first += 500
                repair += 500
                module = self.make('a'*source, retain_percent=75)
                module.compressor.side_effect = [response('x'*first), response('y'*repair), response('unused')]
                metrics = dict(memory_llm_calls=0, memory_tokens=0)
                token = collector.set(metrics)
                try:
                    with self.assertRaisesRegex(ValueError, 'insufficient_progress'):
                        module.compact()
                finally:
                    collector.reset(token)
                event = module.events[-1]
                self.assertEqual(module.compressor.call_count, 2)
                self.assertLess(event['attempts'][1]['requested_tokens'], event['attempts'][0]['requested_tokens'])
                self.assertEqual(event['attempts'][1]['previous_best_tokens'], first)
                self.assertEqual(event['attempts'][1]['improvement_tokens'], first - repair)
                self.assertEqual(event['acceptance_limit_tokens'], (source * 75 // 100) * 110 // 100)
                self.assertEqual(metrics['memory_llm_calls'], 2)
                self.assertEqual(metrics['memory_tokens'], 14)
                self.assertEqual(module.retrieve()[0].text, 'a'*source)
                self.assertEqual(module.depth, 0)
                self.assertFalse(event['committed'])

    def test_two_percent_progress_boundary_and_acceptance_precedes_stagnation(self):
        for repair, expected_calls, success in ((196, 3, True), (197, 2, False)):
            with self.subTest(repair=repair):
                module = self.make('a'*400, retain_percent=25)
                # Both repair candidates remain oversized.
                module.compressor.side_effect = [response('x'*200), response('y'*repair), response('good')]
                if success:
                    event = module.compact()
                    self.assertTrue(event['committed'])
                else:
                    with self.assertRaisesRegex(ValueError, 'insufficient_progress'):
                        module.compact()
                self.assertEqual(module.compressor.call_count, expected_calls)
        module = self.make('a'*200)
        module.compressor.side_effect = [response('x'*111), response('y'*110)]
        event = module.compact()
        self.assertEqual(event['after_tokens'], 110)
        self.assertEqual(event['stop_reason'], 'accepted')

    def test_old_retry_policy_snapshot_cannot_be_restored_as_current(self):
        module = self.make()
        artifact = module.export_state()
        artifact['state']['config']['retry_policy'] = 'priority-source-grounded-stable-goal-v6-tolerance-5pct'
        artifact['sha256'] = compact_module.digest(artifact['state'])
        before = module.inspect()
        with self.assertRaisesRegex(ValueError, 'retry_policy'):
            module.restore_state(artifact)
        self.assertEqual(module.inspect(), before)

    def test_incomplete_candidate_is_never_used_as_a_repair_source(self):
        module = self.make('a'*200)
        outputs = iter([('partial'*30, 'length'), ('x'*111, 'stop'), ('good', 'stop')])
        def generate(*args):
            text, finish = next(outputs)
            memory_response.set({'finish_reason': finish})
            return response(text)
        module.compressor.side_effect = generate
        event = module.compact()
        calls = module.compressor.call_args_list
        self.assertEqual(calls[0].args[1], calls[1].args[1])
        self.assertEqual(calls[2].args[1], 'ORIGINAL CONVERSATION:\n' + 'a'*200 +
                         '\n\nPREVIOUS COMPLETE DRAFT TO REVISE:\n' + 'x'*111)
        self.assertEqual(event['attempts'][2]['input_candidate_artifact'], event['attempts'][1]['candidate_artifact'])
        self.assertEqual(event['attempts'][1]['requested_tokens'], event['attempts'][0]['requested_tokens'])
        self.assertGreater(event['attempts'][1]['max_output_tokens'], event['attempts'][0]['max_output_tokens'])

    def test_draft_edit_recovers_when_original_source_regeneration_ignores_length(self):
        import re
        module = self.make('a'*6395, retain_percent=75)
        def generate(system, user):
            if 'PREVIOUS COMPLETE DRAFT TO REVISE:' not in user:
                return response('x'*5954)
            tokens = int(re.search(r'at most ([0-9,]+) tokens', system).group(1).replace(',', ''))
            self.assertNotIn('retention target is', system)
            self.assertNotIn('active-memory allowance', system)
            return response('x'*tokens)
        module.compressor.side_effect = generate
        event = module.compact()
        self.assertEqual(len(event['attempts']), 2)
        self.assertLessEqual(event['after_tokens'], event['acceptance_limit_tokens'])
        self.assertEqual(event['attempts'][0]['after_tokens'], 5954)

    def test_exhausted_budget_retries_report_measurement_without_changing_state(self):
        module = self.make()
        module.compressor.return_value = response('x'*60)
        before = module.export_state()['state']['entries']
        with self.assertRaisesRegex(ValueError, 'after 2 attempts.*over_budget.*insufficient_progress.*60.*50'):
            module.compact()
        self.assertEqual(module.compressor.call_count, 2)
        self.assertEqual(module.export_state()['state']['entries'], before)
        self.assertEqual(module.depth, 0)
        self.assertTrue(all(a['validation_error'] == 'over_budget' for a in module.events[-1]['attempts']))
        self.assertFalse(module.events[-1]['committed'])
        self.assertEqual([a['requested_tokens'] for a in module.events[-1]['attempts']], [22, 16])

    def test_source_grounded_policy_feedback_and_request_archive(self):
        from ExperimentRecording import get
        for target, draft_tokens, goal, repair_goal, reduction in ((4782, 5301, 2151, 1746, 3555),
                                                                  (4788, 5359, 2154, 1732, 3627)):
            with self.subTest(target=target):
                source = 'Artifact release-7f91 requires approval. '.ljust(target*2, '.')
                module = self.make(source)
                module.compressor.side_effect = [response('x'*draft_tokens), response('Approved facts only.')]
                event = module.compact()
                self.assertEqual(event['retry_policy'], compact_module.COMPACTION_RETRY_POLICY)
                self.assertEqual(event['prompt_sha256'], compact_module.digest(compact_module.COMPACTION_PROMPT))
                self.assertEqual([a['requested_tokens'] for a in event['attempts']], [goal, repair_goal])
                request = get(module.audit_archive, event['attempts'][1]['request_artifact'], 'compaction-input')
                self.assertEqual(request['user_input'], 'ORIGINAL CONVERSATION:\n' + source +
                                 '\n\nPREVIOUS COMPLETE DRAFT TO REVISE:\n' + 'x'*draft_tokens)
                prompt = request['system_prompt']
                self.assertIn(f'The draft measures {draft_tokens} tokens.', prompt)
                self.assertIn(f'approximately {reduction} tokens ({100*reduction/draft_tokens:.1f}%)', prompt)
                self.assertIn('The original conversation is authoritative.', prompt)
                self.assertIn('Drop resolved tasks and routine exchanges', prompt)
                self.assertNotIn('drop facts simply to fit', prompt)

    def test_source_plus_draft_guard_rolls_back_without_another_request(self):
        module = self.make('a'*600000)
        module.compressor.return_value = response('b'*400000)
        before = module.retrieve()
        with self.assertRaisesRegex(ValueError, 'repair input exceeds'):
            module.compact()
        self.assertEqual(module.compressor.call_count, 1)
        self.assertEqual(module.retrieve(), before)
        self.assertEqual(module.events[-1]['attempts'][0]['tokens'], 7)
        self.assertFalse(module.events[-1]['committed'])

    def test_initial_goal_respects_trigger_and_nonzero_rounding(self):
        for target, allowance, expected in ((500, 50, 22), (1, 1, 1), (4788, 5027, 2154)):
            with self.subTest(target=target, allowance=allowance):
                _, _, goal = compact_module.build_compaction_request(
                    'source', target_tokens=target, acceptance_limit=allowance)
                self.assertEqual(goal, expected)

    def test_retry_limit_cannot_be_configured(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported compaction option'):
            self.make(max_attempts=10)
        options = Benchmark.options_for(dataset(), {'module': 'compaction', 'max_attempts': 10})
        self.assertNotIn('max_attempts', options)

    def test_ten_percent_tolerance_boundary_and_rounding(self):
        for target, output, accepted in ((100, 110, True), (100, 111, False),
                                         (4788, 5266, True), (4788, 5267, False),
                                         (4788, 5497, False)):
            with self.subTest(target=target, output=output):
                module = self.make('a'*(target*2))
                module.compressor.return_value = response('x'*output)
                if accepted:
                    event = module.compact()
                    self.assertEqual(len(event['attempts']), 1)
                    self.assertEqual(event['after_tokens'], output)
                    self.assertTrue(event['committed'])
                else:
                    with self.assertRaises(ValueError):
                        module.compact()
                    event = module.events[-1]
                    self.assertEqual(len(event['attempts']), 2)
                    self.assertEqual(module.retrieve()[0].text, 'a'*(target*2))
                self.assertEqual(event['target_tokens'], target)
                self.assertEqual(event['acceptance_limit_tokens'], target*110//100)
                self.assertEqual(event['tolerance_percent'], 10)

    def test_progressing_repairs_still_stop_at_three_attempts(self):
        module = self.make('a'*9578, retain_percent=50)
        module.compressor.side_effect = [response('x'*6000), response('y'*5500),
                                        response('z'*5300), response('short')]
        with self.assertRaisesRegex(ValueError, 'after 3 attempts.*attempt_limit'):
            module.compact()
        event = module.events[-1]
        self.assertEqual(module.compressor.call_count, 3)
        self.assertEqual(event['target_tokens'], 4789)
        self.assertEqual(event['acceptance_limit_tokens'], 5267)
        self.assertEqual(event['stop_reason'], 'attempt_limit')
        self.assertFalse(event['committed'])
        self.assertEqual(module.retrieve()[0].text, 'a'*9578)

    def test_historical_conv41_near_miss_now_succeeds_without_third_call(self):
        module = self.make('a'*6357, retain_percent=75)
        module.compressor.side_effect = [response('x'*5338), response('y'*4906)]
        event = module.compact()
        self.assertEqual(event['target_tokens'], 4767)
        self.assertEqual(event['after_tokens'], 4906)
        self.assertEqual(module.compressor.call_count, 2)
        self.assertTrue(event['committed'])

    def test_tolerance_does_not_expand_memory_or_override_write_threshold(self):
        module = self.make('a'*100, retain_percent=99)
        module.compressor.return_value = response('x'*101)
        with self.assertRaises(ValueError):
            module.compact()
        self.assertEqual(module.events[-1]['acceptance_limit_tokens'], 100)
        module = self.make('', compaction_mode='repeated', compaction_trigger_tokens=50)
        module.compressor.side_effect = [response('x'*52), response('x'*50)]
        module.write(MemoryEntry('a'*100))
        self.assertEqual(module.events[-1]['acceptance_limit_tokens'], 50)
        self.assertEqual([a['status'] for a in module.events[-1]['attempts']], ['invalid', 'accepted'])

    def test_length_cutoff_after_oversized_draft_can_use_remaining_third_attempt(self):
        module = self.make('a'*9526)
        outputs = iter([('x'*5453, 'stop'), ('partial'*470, 'length'), ('good'*1200, 'stop')])
        def generate(*args):
            text, finish = next(outputs)
            memory_response.set(dict(finish_reason=finish))
            return response(text)
        module.compressor.side_effect = generate
        event = module.compact()
        self.assertEqual(event['target_tokens'], 4763)
        self.assertEqual(event['acceptance_limit_tokens'], 5239)
        self.assertEqual(event['after_tokens'], 4800)
        self.assertEqual(len(event['attempts']), 3)
        self.assertEqual([a.get('validation_error') for a in event['attempts']],
                         ['over_budget', 'incomplete_response', None])
        self.assertEqual(event['attempts'][1]['max_output_tokens'], 13431)
        self.assertEqual(event['attempts'][2]['max_output_tokens'], 16384)
        self.assertEqual(event['attempts'][2]['requested_tokens'], event['attempts'][1]['requested_tokens'])
        self.assertEqual(event['attempts'][2]['input_candidate_artifact'],
                         event['attempts'][0]['candidate_artifact'])
        self.assertTrue(event['committed'])

    def test_length_stop_is_not_accepted_as_complete_summary(self):
        module = self.make()
        def incomplete(*args):
            memory_response.set({'finish_reason': 'length'})
            return response('short')
        module.compressor.side_effect = incomplete
        with self.assertRaises(ValueError):
            module.compact()
        self.assertEqual(module.compressor.call_count, 3)
        self.assertTrue(all(a['validation_error'] == 'incomplete_response' for a in module.events[-1]['attempts']))
        self.assertTrue(all(a['after_tokens'] == len('short') for a in module.events[-1]['attempts']))
        self.assertEqual(module.events[-1]['attempts'][1]['requested_tokens'],
                         module.events[-1]['attempts'][0]['requested_tokens'])
        self.assertGreater(module.events[-1]['attempts'][1]['max_output_tokens'],
                           module.events[-1]['attempts'][0]['max_output_tokens'])

    def test_tiny_budget_and_provider_guard_fail_without_calling(self):
        for text, percent in [('a', .1), ('x'*1_000_000, 50)]:
            module = self.make(text, retain_percent=percent)
            with self.assertRaises(ValueError):
                module.compact()
            module.compressor.assert_not_called()

    def test_empty_length_limited_response_increases_generation_budget(self):
        module = self.make()
        def generate(*args):
            memory_response.set({'finish_reason': 'length'})
            return response('')
        module.compressor.side_effect = generate
        with self.assertRaises(ValueError):
            module.compact()
        attempts = module.events[-1]['attempts']
        self.assertTrue(all(a['validation_error'] == 'incomplete_response' for a in attempts))
        self.assertEqual(attempts[0]['requested_tokens'], attempts[1]['requested_tokens'])
        self.assertLess(attempts[0]['max_output_tokens'], attempts[1]['max_output_tokens'])
        self.assertLessEqual(attempts[-1]['max_output_tokens'], compact_module.MAX_COMPACTION_OUTPUT_TOKENS)

    def test_oversized_append_retries_against_trigger_limit(self):
        module = self.make('', compaction_mode='repeated', compaction_trigger_tokens=20)
        module.compressor.side_effect = [response('x'*30), response('summary')]
        module.write(MemoryEntry('A'*100, {'dialogue_id': 'D1:1'}))
        self.assertEqual(module.retrieve()[0].text, 'summary')
        event = module.events[-1]
        self.assertEqual(event['target_tokens'], 50)
        self.assertEqual(event['acceptance_limit_tokens'], 20)
        self.assertEqual([a['status'] for a in event['attempts']], ['invalid', 'accepted'])
        self.assertTrue(event['committed'])
        self.assertEqual(module.ingested_entries, 1)

    def test_candidate_archive_failure_retains_known_usage_and_is_fatal(self):
        module = self.make()
        original = compact_module.capture
        def capture(kind, value):
            if kind == 'compaction-candidate':
                raise OSError('disk full')
            return original(kind, value)
        metrics = dict(memory_llm_calls=0, memory_tokens=0)
        token = collector.set(metrics)
        try:
            with patch.object(compact_module, 'capture', side_effect=capture):
                with self.assertRaises(CheckpointError) as failure:
                    module.compact()
        finally:
            collector.reset(token)
        self.assertTrue(failure.exception.persistence_failure)
        self.assertEqual(metrics['memory_llm_calls'], 1)
        self.assertEqual(metrics['memory_tokens'], 7)
        self.assertEqual(module.compressor.call_count, 1)
        self.assertEqual(module.events[-1]['attempts'][0]['tokens'], 7)
        self.assertEqual(module.retrieve()[0].text, 'a'*100)
        self.assertFalse(module.events[-1]['committed'])

    def test_measured_feedback_tightens_goal_and_guides_revision(self):
        import re
        module = self.make('a'*1000)
        def approximate(system, source):
            requested = int(re.search(r'at most ([0-9,]+) tokens', system).group(1).replace(',', ''))
            if 'The draft measures' in system:
                measured = int(re.search(r'The draft measures (\d+) tokens', system).group(1))
                reduction = int(re.search(r'approximately (\d+) tokens', system).group(1))
                return response('x' * (measured - reduction))
            return response('x' * int(requested * 3))
        module.compressor.side_effect = approximate
        event = module.compact()
        self.assertEqual(len(event['attempts']), 2)
        self.assertEqual(event['attempts'][0]['status'], 'invalid')
        self.assertLessEqual(event['after_tokens'], event['target_tokens'])
        self.assertEqual([a['requested_tokens'] for a in event['attempts']], [225, 150])

    def test_exact_token_goal_and_output_cap_use_provider_tokenizer(self):
        class TwoCharactersPerToken(FakeTokenizer):
            def count(self, text):
                return (len(text) + 1) // 2
        module = self.make('a'*200)
        module.tokenizer = TwoCharactersPerToken()
        module.compressor.return_value = response('b'*100)
        event = module.compact()
        self.assertEqual(event['target_tokens'], 50)
        self.assertEqual(event['acceptance_limit_tokens'], 55)
        self.assertEqual(event['attempts'][0]['requested_tokens'], 22)
        self.assertEqual(event['attempts'][0]['max_output_tokens'], 55 + 8192)
        prompt = module.compressor.call_args.args[0]
        self.assertIn('at most 22 tokens', prompt)
        self.assertNotIn('hard output limit', prompt)
        self.assertIn('Keep outstanding commitments', prompt)

    def test_api_cap_reserves_reasoning_without_expanding_memory_allowance(self):
        from Diagnostics import memory_request_options
        module = self.make('a'*100)
        observed = []
        def generate(*args):
            observed.append(memory_request_options.get()['max_tokens'])
            return response('short')
        module.compressor.side_effect = generate
        event = module.compact()
        self.assertEqual(observed, [event['acceptance_limit_tokens'] + 8192])
        self.assertEqual(event['acceptance_limit_tokens'], 55)

    def test_reasoning_tokens_do_not_crowd_out_complete_memory(self):
        from Diagnostics import memory_request_options
        module = self.make('a'*10000)
        def generate(*args):
            cap = memory_request_options.get()['max_tokens']
            # A 4,000-token memory plus 6,000 reasoning tokens cannot complete
            # under the old 5,250-token cap, but fits the reserved budget.
            complete = cap >= 10000
            memory_response.set(dict(finish_reason='stop' if complete else 'length',
                                     completion_tokens=min(cap, 10000)))
            return response('x'*4000 if complete else '')
        module.compressor.side_effect = generate
        event = module.compact()
        self.assertEqual(len(event['attempts']), 1)
        self.assertEqual(event['target_tokens'], 5000)
        self.assertEqual(event['after_tokens'], 4000)
        self.assertEqual(event['acceptance_limit_tokens'], 5500)
        self.assertEqual(event['attempts'][0]['response']['completion_tokens'], 10000)

    def test_length_retry_gets_more_generation_room_without_squeezing_text_goal(self):
        from Diagnostics import memory_request_options
        module = self.make('a'*100)
        caps = []
        def generate(*args):
            cap = memory_request_options.get()['max_tokens']
            caps.append(cap)
            complete = cap >= 10000
            memory_response.set(dict(finish_reason='stop' if complete else 'length'))
            return response('short' if complete else 'partial')
        module.compressor.side_effect = generate
        event = module.compact()
        self.assertEqual(caps, [8247, 12343])
        self.assertEqual([a['requested_tokens'] for a in event['attempts']], [22, 22])
        self.assertEqual([a['input_kind'] for a in event['attempts']], ['conversation', 'conversation'])
        self.assertEqual(event['max_output_tokens'], caps[-1])

    def test_generation_ceiling_remains_bounded_when_length_retries_exhaust(self):
        module = self.make('a'*40000)
        def generate(*args):
            memory_response.set(dict(finish_reason='length'))
            return response('short')
        module.compressor.side_effect = generate
        with self.assertRaisesRegex(ValueError, 'incomplete_response'):
            module.compact()
        self.assertEqual(module.retrieve()[0].text, 'a'*40000)
        self.assertEqual([a['max_output_tokens'] for a in module.events[-1]['attempts']],
                         [compact_module.MAX_COMPACTION_OUTPUT_TOKENS]*3)

    def test_transaction_archive_failure_rolls_back_manual_and_repeated_commits(self):
        for repeated in (False, True):
            with self.subTest(repeated=repeated):
                module = self.make('A'*30, compaction_mode='repeated' if repeated else 'one_shot',
                                   compaction_trigger_tokens=40)
                before = module.inspect()
                original = compact_module.capture
                def capture(kind, value):
                    if kind == 'compaction-transaction-state':
                        raise OSError('transaction archive unavailable')
                    return original(kind, value)
                with patch.object(compact_module, 'capture', side_effect=capture):
                    with self.assertRaises(CheckpointError):
                        if repeated:
                            module.write(MemoryEntry('B'*20))
                        else:
                            module.compact()
                after = module.inspect()
                self.assertEqual(after['entries'], before['entries'])
                self.assertEqual(after['config'], before['config'])
                self.assertTrue(all(e['committed'] is False for e in module.events))

    def test_final_checkpoint_failure_is_fatal_and_preserves_active_memory(self):
        module = self.make()
        callback = Mock(side_effect=[None, OSError('checkpoint unavailable')])
        token = compact_module.checkpoint.set(callback)
        try:
            with self.assertRaises(CheckpointError) as error:
                module.compact()
        finally:
            compact_module.checkpoint.reset(token)
        self.assertTrue(error.exception.persistence_failure)
        self.assertEqual(module.retrieve()[0].text, 'a'*100)
        self.assertEqual(module.compressor.call_count, 1)
        self.assertFalse(module.events[-1]['committed'])

    def test_partial_transaction_archive_failure_restores_both_staged_operations(self):
        module = self.make('A'*30, compaction_mode='repeated', compaction_trigger_tokens=40)
        module.compressor.return_value = response('short')
        before = module.inspect()
        original = compact_module.capture
        saved = 0
        def capture(kind, value):
            nonlocal saved
            if kind == 'compaction-transaction-state':
                saved += 1
                if saved == 2:
                    raise OSError('second transaction snapshot failed')
            return original(kind, value)
        with patch.object(compact_module, 'capture', side_effect=capture):
            with self.assertRaises(CheckpointError):
                module.write(MemoryEntry('B'*100, {'dialogue_id': 'D1:2'}))
        after = module.inspect()
        self.assertEqual(after['entries'], before['entries'])
        self.assertEqual(after['config'], before['config'])
        self.assertEqual(len(module.events), 2)
        from ExperimentRecording import get
        for event in module.events:
            self.assertFalse(event['committed'])
            state = get(module.audit_archive, event['transaction_state_artifact'])
            self.assertEqual(state['entries'], before['entries'])
            self.assertEqual(state['depth'], 0)

    def test_initial_checkpoint_failure_never_sends_a_paid_request(self):
        module = self.make()
        token = compact_module.checkpoint.set(Mock(side_effect=OSError('checkpoint unavailable')))
        try:
            with self.assertRaises(CheckpointError):
                module.compact()
        finally:
            compact_module.checkpoint.reset(token)
        module.compressor.assert_not_called()
        self.assertEqual(module.depth, 0)

    def test_repeated_lineage_reuses_only_compacted_state(self):
        module = self.make('', compaction_mode='repeated', compaction_trigger_tokens=45)
        module.compressor.side_effect = [response('first'), response('second')]
        module.write(MemoryEntry('A'*30, {'dialogue_id': 'D1:1'}))
        module.write(MemoryEntry('B'*30, {'dialogue_id': 'D1:2'}))
        module.write(MemoryEntry('C'*30, {'dialogue_id': 'D1:3'}))
        second_source = module.compressor.call_args.args[1]
        self.assertIn('first', second_source)
        self.assertNotIn('A'*30, second_source)
        self.assertEqual(module.depth, 2)
        self.assertEqual(module.events[1]['parent_event_id'], module.events[0]['event_id'])
        self.assertEqual(module.retrieve()[0].metadata['source_ids'], ['D1:1', 'D1:2'])
        self.assertEqual(module.retrieve()[-1].metadata['dialogue_id'], 'D1:3')

    def test_failed_oversized_append_rolls_back_prior_staged_compaction(self):
        module = self.make('A'*30, compaction_mode='repeated', compaction_trigger_tokens=40)
        module.compressor.side_effect = [response('short')] + [response('bad'*50)]*5
        before = module.retrieve()
        with self.assertRaises(ValueError):
            module.write(MemoryEntry('B'*100))
        self.assertEqual(module.retrieve(), before)
        self.assertEqual(module.depth, 0)
        self.assertEqual(module.ingested_entries, 1)
        self.assertTrue(all(not e['committed'] for e in module.events))

    def test_oversized_first_entry_and_final_fit_failure(self):
        module = self.make('', compaction_mode='repeated', compaction_trigger_tokens=20)
        module.compressor.return_value = response('x'*30)
        with self.assertRaises(ValueError):
            module.write(MemoryEntry('A'*100))
        self.assertEqual(module.retrieve(), [])
        self.assertFalse(module.events[-1]['committed'])
        module.compressor.return_value = response('short')
        module.write(MemoryEntry('A'*100))
        self.assertEqual(module.depth, 1)

    def test_cancel_after_generation_preserves_state(self):
        module = self.make()
        cancel = threading.Event()
        def stop(*args):
            cancel.set()
            return response()
        module.compressor.side_effect = stop
        token = cancel_event.set(cancel)
        try:
            with self.assertRaises(RequestCancelled):
                module.compact()
        finally:
            cancel_event.reset(token)
        self.assertEqual(module.retrieve()[0].text, 'a'*100)
        self.assertFalse(module.events[-1]['committed'])

    def test_source_scope_incomplete_entries_and_inspection_detachment(self):
        module = self.make('', compaction_source_entries=2)
        for text in ('first', 'second', 'third'):
            module.write(MemoryEntry(text))
        module.write(MemoryEntry('unfinished', {'completed': False}))
        module.write(MemoryEntry(' '))
        self.assertEqual([e.text for e in module.retrieve()], ['second', 'third'])
        self.assertEqual(module.inspect()['config']['omitted_source_entries'], 1)
        state = module.inspect()
        state['entries'][0]['text'] = 'changed'
        self.assertEqual(module.retrieve()[0].text, 'second')

    def test_complete_context_is_not_silently_packed_or_ranked(self):
        module = self.make()
        with self.assertRaisesRegex(ValueError, 'No secondary packing'):
            build_memory_context(module, 'query', 20, FakeTokenizer())
        with self.assertRaises(ValueError):
            build_memory_context(module, 'query', 200, FakeTokenizer(), 1)
        self.assertEqual(build_memory_context(module, '', 100, FakeTokenizer())['memory_context_tokens'], 100)

    def test_frozen_artifact_roundtrip_and_identity_mismatches(self):
        module = self.make()
        module.compact()
        artifact = module.export_state()
        restored = self.make('')
        restored.restore_state(artifact)
        self.assertEqual(restored.inspect(), module.inspect())
        restored.compressor.assert_not_called()
        broken = deepcopy(artifact)
        broken['state']['entries'][0]['text'] = 'tampered'
        with self.assertRaises(ValueError):
            restored.restore_state(broken)
        with self.assertRaises(ValueError):
            self.make('', retain_percent=25).restore_state(artifact)
        invalid = deepcopy(artifact)
        invalid['state']['config']['depth'] = -1
        invalid['sha256'] = compact_module.digest(invalid['state'])
        before = restored.inspect()
        with self.assertRaises(ValueError):
            restored.restore_state(invalid)
        self.assertEqual(restored.inspect(), before)

    def test_old_prompt_frozen_state_is_not_reused_by_new_policy(self):
        module = self.make()
        module.compact()
        artifact = module.export_state()
        artifact['state']['config']['prompt_sha256'] = compact_module.digest('old exhaustive-preservation prompt')
        artifact['sha256'] = compact_module.digest(artifact['state'])
        restored = self.make('current memory')
        before = restored.inspect()
        with self.assertRaisesRegex(ValueError, 'prompt_sha256'):
            restored.restore_state(artifact)
        self.assertEqual(restored.inspect(), before)
        restored.compressor.assert_not_called()

    def test_legacy_frozen_state_keeps_its_recorded_benchmark_tokenizer(self):
        from Embeddings import MODEL_NAME
        from MemoryContext import TOKENIZER_REVISION
        legacy = FakeTokenizer()
        legacy.identity = dict(id=MODEL_NAME, revision=TOKENIZER_REVISION,
                              artifact_sha256='legacy', method='fixed-benchmark-wordpiece',
                              exact_provider_tokens=False)
        original = Compaction(tokenizer=legacy, compressor=Mock(return_value=response()))
        original.write(MemoryEntry('legacy memory'))
        artifact = original.export_state()
        provider = FakeTokenizer()
        provider.identity = dict(id='deepseek-flash', model='deepseek tokenizer',
                                 revision='pinned', artifact_sha256='provider',
                                 method='pinned-provider-tokenizer', exact_provider_tokens=True)
        restored = Compaction(tokenizer=provider, compressor=Mock(return_value=response()))
        with patch('MemoryContext.get_benchmark_tokenizer', return_value=legacy):
            restored.restore_state(artifact)
        self.assertIs(restored.tokenizer, legacy)
        self.assertEqual(restored.inspect(), original.inspect())

    def test_write_waits_for_manual_compaction_without_losing_new_turn(self):
        module = self.make()
        entered, release, wrote = threading.Event(), threading.Event(), threading.Event()
        errors = []
        def blocked(*args):
            entered.set()
            if not release.wait(5):
                raise RuntimeError('test did not release compressor')
            return response('short')
        module.compressor.side_effect = blocked
        def compact():
            try:
                module.compact()
            except Exception as error:
                errors.append(error)
        def write():
            module.write(MemoryEntry('new turn'))
            wrote.set()
        first = threading.Thread(target=compact)
        second = threading.Thread(target=write)
        first.start()
        try:
            self.assertTrue(entered.wait(5))
            second.start()
            self.assertFalse(wrote.wait(.05))
        finally:
            release.set()
            first.join(5)
            if second.ident:
                second.join(5)
        self.assertEqual(errors, [])
        self.assertEqual([e.text for e in module.retrieve()], ['short', 'new turn'])

    def test_sweep_conditions_share_raw_identity_and_use_separate_ratios(self):
        sys.path.insert(0, 'tools')
        from compaction_sweep import make_campaign
        data = dataset()
        campaign = make_campaign(data, [100, 50, 12.5], source_entries=10, repeats=2)
        self.assertEqual(len(campaign['conditions']), 6)
        self.assertEqual([c['options']['retain_percent'] for c in campaign['conditions'][:3]], [100, 50, 12.5])
        self.assertEqual(campaign['sources'][0]['conversation_sha256'], compact_module.digest(data[0]['conversation']))


class CompactionIntegrationTests(unittest.TestCase):
    def test_report_and_reader_use_provider_tokenizer_without_loading_minilm(self):
        provider = FakeTokenizer()
        provider.identity = dict(id='deepseek-flash', revision='provider-v1', artifact_sha256='provider')
        job = Benchmark.BenchmarkJob(dataset(2), dict(module='compaction'))
        with patch.object(Benchmark, 'get_benchmark_tokenizer', side_effect=AssertionError('unexpected MiniLM load')), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=provider), \
             patch.object(compact_module, 'call_api', return_value=response('Bob: Google')), \
             patch.object(Benchmark, 'client', FakeOpenAIClient()), \
             patch.object(Benchmark, 'judge_answer', return_value=(json.loads(judgment(1)), .01, 7)):
            job.run()
        result = job.snapshot()
        self.assertEqual(result['status'], 'completed', result.get('error'))
        self.assertEqual(result['tokenizer'], provider.identity)
        self.assertEqual(result['tokenizer_revision'], provider.identity['revision'])
        self.assertEqual(result['memories'][0]['memory']['config']['tokenizer'], provider.identity)
        self.assertTrue(all(c['diagnostics']['tokenizer'] == provider.identity for c in result['cases']))

    def run_job(self, **options):
        job = Benchmark.BenchmarkJob(dataset(2), dict(module='compaction', **options))
        with patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=FakeTokenizer()), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
             patch.object(compact_module, 'call_api', return_value=response('Bob: Google')), \
             patch.object(Benchmark, 'client', FakeOpenAIClient()), \
             patch.object(Benchmark, 'judge_answer', return_value=judgment(1)):
            job.run()
        return job

    def test_one_shot_reuses_one_state_without_claiming_evidence_recall(self):
        job = self.run_job(retain_percent=50)
        result = job.snapshot()
        self.assertEqual(len(result['cases']), 2)
        memory = result['memories'][0]
        self.assertEqual(memory['ingestion']['memory_llm_calls'], 1)
        hashes = {c['diagnostics']['compaction_state_sha256'] for c in result['cases']}
        self.assertEqual(len(hashes), 1)
        self.assertTrue(all(c['evidence_recall'] is None for c in result['cases']))
        derived = enrich_report(result)['comparison']['rows'][0]['overall']['compaction']
        self.assertEqual(derived['attempt_count'], 1)
        self.assertEqual(derived['requested_retain_percent'], 50)
        self.assertGreater(derived['total_seconds'], 0)

    def test_repeated_mode_does_not_force_final_compaction(self):
        result = self.run_job(compaction_mode='repeated', compaction_trigger_tokens=2000).snapshot()
        self.assertEqual(result['memories'][0]['ingestion']['memory_llm_calls'], 0)
        self.assertEqual(result['memories'][0]['memory']['config']['depth'], 0)
        self.assertEqual(enrich_report(result)['comparison']['rows'][0]['overall']['compaction']['attempt_count'], 0)

    def test_third_attempt_recovery_reaches_qa_and_records_all_costs(self):
        job = Benchmark.BenchmarkJob(dataset(2), dict(module='compaction'))
        with patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=FakeTokenizer()), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
             patch.object(compact_module, 'call_api', side_effect=[response('x'*200), response('y'*150), response('Google')]) as compressor, \
             patch.object(Benchmark, 'client', FakeOpenAIClient()), \
             patch.object(Benchmark, 'judge_answer', return_value=(json.loads(judgment(1)), .01, 7)):
            job.run()
        result = job.snapshot()
        self.assertEqual(result['ingestion_outcome']['status'], 'successful')
        self.assertEqual(compressor.call_count, 3)
        self.assertTrue(all(c['correct'] == 1 for c in result['cases']))
        self.assertEqual(result['memories'][0]['ingestion']['memory_tokens'], 21)
        self.assertEqual(enrich_report(result)['comparison']['rows'][0]['overall']['compaction']['attempt_count'], 3)
        from ExperimentRecording import validate
        validate(result)

    def test_archive_failure_stops_later_conversations_without_losing_paid_usage(self):
        data = dataset(1)
        other = deepcopy(data[0])
        other['sample_id'] = 'two'
        data.append(other)
        job = Benchmark.BenchmarkJob(data, dict(module='compaction'))
        original = compact_module.capture
        def capture(kind, value):
            if kind == 'compaction-candidate':
                raise OSError('disk full')
            return original(kind, value)
        with patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=FakeTokenizer()), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
             patch.object(compact_module, 'call_api', return_value=response('Google')) as compressor, \
             patch.object(compact_module, 'capture', side_effect=capture), \
             patch.object(Benchmark, 'client', side_effect=AssertionError('no QA after lost checkpoint')):
            job.run()
        result = job.snapshot()
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(compressor.call_count, 1)
        self.assertEqual(len(result['memories']), 1)
        self.assertEqual(result['memories'][0]['ingestion']['memory_tokens'], 7)
        self.assertFalse(result['memories'][0]['formation_complete'])

    def test_resume_reuses_frozen_memory_and_preserves_original_cost(self):
        previous = self.run_job().snapshot()
        previous['cases'][0].update(correct=None, judge_error='retry')
        resumed = Benchmark.BenchmarkJob.resume(dataset(2), previous)
        with patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=FakeTokenizer()), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
             patch.object(compact_module, 'call_api', side_effect=AssertionError('must reuse')), \
             patch.object(Benchmark, 'judge_answer', return_value=judgment(1)):
            resumed.run()
        current = resumed.snapshot()
        self.assertEqual(current['memories'][0]['ingestion']['memory_llm_calls'], 0)
        self.assertIn('reused_artifact_sha256', current['memories'][0]['ingestion'])
        metric = enrich_report(current)['comparison']['rows'][0]['overall']['compaction']
        self.assertEqual(metric['attempt_count'], 1)
        previous['memory_prompt_hash'] = 'different'
        with self.assertRaises(ValueError):
            Benchmark.BenchmarkJob.resume(dataset(2), previous)

    def test_chat_manual_compaction_and_fixed_settings(self):
        app.chat_memory_modules.clear()
        self.addCleanup(app.chat_memory_modules.clear)
        client = app.app.test_client()
        with patch.object(compact_module, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
             patch.object(ReAct, 'client', FakeOpenAIClient()), \
             patch.object(compact_module, 'call_api', return_value=response('cat')):
            options = dict(compaction_mode='one_shot', retain_percent=50)
            sent = client.post('/get', json=dict(message='cat', chat_id='compact-test', memory_module='compaction', memory_options=options))
            self.assertEqual(sent.status_code, 200, sent.json)
            result = client.post('/api/chats/compact-test/compact', json={'retain_percent': 25})
            self.assertEqual(result.status_code, 200, result.json)
            self.assertLessEqual(result.json['event']['actual_retain_percent'], 25)
            snapshot = client.get('/api/chats/compact-test/diagnostics').json
            self.assertEqual(snapshot['turns'][-1]['operation'], 'manual_compaction')
            self.assertEqual(snapshot['turns'][-1]['memory_tokens'], 7)
            self.assertEqual(snapshot['memory_options']['retain_percent'], 50)
            self.assertEqual(client.post('/api/chats/compact-test/compact', json={'retain_percent': True}).status_code, 400)
            self.assertEqual(client.post('/api/chats/missing/compact', json={}).status_code, 404)


if __name__ == '__main__':
    unittest.main()
