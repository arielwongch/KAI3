"""Run-scoped migration guards; saved predictions and archives remain immutable."""
from copy import deepcopy
import json
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, 'tools')
import recover_compaction_policy as recovery
from test_compaction_evaluation import run_fixture, dataset
import Benchmark
import Compaction
import ExperimentRecording as recording
from AuditProvenance import digest
from CampaignAnalysis import compare_campaigns
from benchmark_helpers import FakeTokenizer
from test_memory_integration import FakeOpenAIClient
from test_binary_benchmark import judgment


class PolicyRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = run_fixture(50)

    def previous(self):
        previous = deepcopy(self.base)
        previous['run_id'] = recovery.RUN_ID
        previous['memory_prompt_hash'] = recovery.OLD_PROMPT
        sources = previous['code_identity']['source_files']
        sources.pop('tools/recover_compaction_policy.py')
        for name, (old, _) in recovery.SOURCE_CHANGES.items():
            sources[name] = old
        previous['code_identity']['source_sha256'] = digest(sources)
        for case in previous['cases']:
            if case['sample_id'] == 'B':
                case.update(prediction=None, correct=None, score=None, case_state='ingestion_blocked', error='formation failed')
        for memory in previous['memories']:
            if memory['sample_id'] == 'B':
                memory.update(formation_complete=False, error='formation failed')
        return previous

    def test_recovery_preserves_history_and_only_rebuilds_failed_sample(self):
        previous = self.previous()
        before = deepcopy(previous)
        with patch.object(Compaction, 'call_api', side_effect=AssertionError('validation cannot call provider')):
            migrated, summary = recovery.prepare_recovery(previous, dataset())
        self.assertEqual(previous, before)
        self.assertEqual(migrated['cases'], before['cases'])
        self.assertEqual(migrated['memories'], before['memories'])
        self.assertEqual(migrated['recording'], before['recording'])
        self.assertEqual(summary['saved_answers'], 2)
        self.assertEqual(summary['rebuild_samples'], ['B'])
        self.assertEqual(migrated['policy_migrations'][0]['from_code_identity'], before['code_identity'])
        self.assertEqual(migrated['policy_migrations'][0]['original_report_sha256'], recording.sha256(before))
        job = Benchmark.BenchmarkJob.resume(dataset(), migrated)
        with patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
             patch.object(Compaction, 'call_api', return_value=('Rome.', 0, 7)) as compact, \
             patch.object(Benchmark, 'client', FakeOpenAIClient('Rome')), \
             patch.object(Benchmark, 'judge_answer', return_value=(json.loads(judgment(1)), .01, 7)):
            job.run()
        self.assertEqual(job.result['status'], 'completed', job.result.get('error'))
        self.assertEqual(compact.call_count, 1)
        self.assertEqual([m['sample_id'] for m in job.result['memories']], ['B'])
        self.assertEqual(job.result['cases'][:2], before['cases'][:2])
        self.assertTrue(all(c.get('correct') is not None for c in job.result['cases']))
        self.assertEqual(job.result['policy_migrations'], migrated['policy_migrations'])
        recording.validate(job.result)
        second = Benchmark.BenchmarkJob.resume(dataset(), job.snapshot())
        self.assertEqual(second.result['policy_migrations'], migrated['policy_migrations'])
        with self.assertRaisesRegex(ValueError, 'not a fixed experimental condition'):
            compare_campaigns([job.snapshot()], [self.base])

    def test_unrelated_run_source_or_prompt_changes_are_rejected(self):
        for change in ('run', 'prompt', 'source', 'corrupt_identity', 'active', 'partial_answer', 'reusable_failed'):
            with self.subTest(change=change):
                previous = self.previous()
                if change == 'run':
                    previous['run_id'] = 'another-run'
                elif change == 'prompt':
                    previous['memory_prompt_hash'] = 'another-prompt'
                elif change == 'source':
                    previous['code_identity']['source_files']['src/API.py'] = 'unknown'
                    previous['code_identity']['source_sha256'] = digest(previous['code_identity']['source_files'])
                elif change == 'corrupt_identity':
                    previous['code_identity']['source_sha256'] = 'invalid'
                elif change == 'active':
                    previous['status'] = 'running'
                elif change == 'partial_answer':
                    previous['cases'][-1]['prediction'] = 'already paid answer'
                else:
                    previous['memories'][-1].update(formation_complete=True, error=None)
                with self.assertRaises(ValueError):
                    recovery.prepare_recovery(previous, dataset())

    def test_normal_resume_still_rejects_old_policy(self):
        with self.assertRaisesRegex(ValueError, 'code_identity'):
            Benchmark.BenchmarkJob.resume(dataset(), self.previous())


if __name__ == '__main__':
    unittest.main()
