"""Offline restart-to-completion checks for paid answers and frozen compaction."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, 'src')
os.environ.setdefault('DEEPSEEK_API_KEY', 'test-only')
import app
import Benchmark
import BenchmarkWorker
import Compaction
import ExperimentRecording as recording
from AuditProvenance import code_identity, digest
from BenchmarkStore import Lease, atomic_json, path_for, read_json
from benchmark_helpers import FakeTokenizer
from test_benchmark_recovery import ProviderError
from test_binary_benchmark import judgment
from test_memory_integration import FakeOpenAIClient


def dataset():
    return [dict(sample_id='one', conversation={'session_1': [
        dict(speaker='Alice', dia_id='D1:1', text='I live in Rome. ' * 40)]},
        qa=[dict(question=f'Where {i}?', answer='Rome', category=4) for i in range(3)])]


class ImmediateThread:
    def __init__(self, target, **kwargs):
        self.target = target
    def start(self):
        self.target()
    def is_alive(self):
        return False


class ResumeIntegrityTests(unittest.TestCase):
    def test_disk_cancel_set_is_idempotent_and_visible_to_other_instances(self):
        with tempfile.TemporaryDirectory() as directory:
            path = path_for(directory, 'test', '.cancel')
            first, second = BenchmarkWorker.DiskCancel(path), BenchmarkWorker.DiskCancel(path)
            self.assertFalse(second.wait(0))
            first.set()
            first.set()
            self.assertTrue(path.exists())
            self.assertTrue(second.is_set())
            self.assertTrue(second.wait(0))

    def test_detached_worker_handles_cancellation_during_compaction(self):
        with tempfile.TemporaryDirectory() as directory:
            job = Benchmark.BenchmarkJob(dataset(), dict(module='compaction', background=True))
            run_id = job.result['run_id']
            atomic_json(path_for(directory, run_id, '.input.json'),
                        dict(dataset=job.data, snapshot=job.snapshot()))
            with patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
                 patch.object(Compaction, 'call_api', side_effect=Benchmark.RequestCancelled('cancelled during compaction')), \
                 patch.object(Benchmark, 'client', side_effect=AssertionError('no QA after cancellation')):
                BenchmarkWorker.run_worker(directory, run_id)
            result = read_json(path_for(directory, run_id))
            self.assertEqual(result['status'], 'cancelled', result.get('error'))
            self.assertIsNone(result.get('error'))
            self.assertTrue(path_for(directory, run_id, '.cancel').exists())
            self.assertFalse(result['memories'][0]['formation_complete'])
            self.assertEqual(result['memories'][0]['ingestion']['outcome'], 'cancelled')
            self.assertEqual(result['cases'], [])
            recording.validate(result)

    def failed_run(self, background=False, tokenizer=None, data=None):
        tokenizer = tokenizer or FakeTokenizer()
        job = Benchmark.BenchmarkJob(data or dataset(), dict(module='compaction', question_limit=0, all_conversations=True,
                                                     background=background))
        fake = FakeOpenAIClient(['Rome', judgment(0), 'Rome'])
        create = fake.chat.completions.create
        def request(**kwargs):
            if len(fake.calls) == 3:
                raise ProviderError(402)
            return create(**kwargs)
        with patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=tokenizer), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=tokenizer), \
             patch.object(Compaction, 'call_api', return_value=('Rome.', 0, 7)), \
             patch.object(Benchmark, 'client', fake), \
             patch.object(fake.chat.completions, 'create', side_effect=request):
            job.run()
        previous = job.snapshot()
        self.assertEqual(previous['status'], 'failed', previous.get('error'))
        self.assertEqual(previous['cases'][0]['correct'], 0)
        self.assertEqual(previous['cases'][1]['prediction'], 'Rome')
        self.assertIsNone(previous['cases'][1]['correct'])
        return previous

    def test_disk_restart_resume_preserves_answers_and_frozen_memory_in_both_workers(self):
        for background in (False, True):
            with self.subTest(background=background), tempfile.TemporaryDirectory() as directory, \
                 patch.object(app, 'RUN_STORE', directory), patch.object(app, 'jobs', {}), \
                 patch.object(app, '_history_index', None):
                previous = self.failed_run(background)
                # This run predates the unrelated LongMemEval runner.
                for source in ('src/LongMemEval.py', 'tools/longmemeval.py'):
                    previous['code_identity']['source_files'].pop(source, None)
                previous['code_identity']['source_sha256'] = digest(previous['code_identity']['source_files'])
                run_id = previous['run_id']
                atomic_json(path_for(directory, run_id), previous)
                atomic_json(path_for(directory, run_id, '.input.json'), dict(dataset=dataset(), snapshot=previous))
                # No browser dataset or in-memory job survives the simulated restart.
                fake = FakeOpenAIClient('Rome')
                create = fake.chat.completions.create
                def response(**kwargs):
                    value = create(**kwargs)
                    value.choices[0].message.content = judgment(1) if 'response_format' in kwargs else 'Rome'
                    return value
                def launch(root, job):
                    job.result['worker'] = dict(mode='detached')
                    atomic_json(path_for(root, run_id, '.input.json'), dict(dataset=job.data, snapshot=job.snapshot()))
                    BenchmarkWorker.run_worker(root, run_id)
                with patch.object(app, 'Thread', ImmediateThread), patch.object(app, 'launch', side_effect=launch), \
                     patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=FakeTokenizer()), \
                     patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
                     patch.object(Benchmark, 'client', fake), \
                     patch.object(fake.chat.completions, 'create', side_effect=response), \
                     patch.object(Compaction, 'call_api', side_effect=AssertionError('must reuse frozen compaction')):
                    response = app.app.test_client().post(f'/api/benchmarks/{run_id}/resume', json={})
                    self.assertEqual(response.status_code, 202, response.json)
                    current = read_json(path_for(directory, run_id))
                    self.assertEqual(current['status'], 'completed', current.get('error'))
                    self.assertEqual(len(fake.calls), 3)  # judge saved prediction + answer/judge pending question
                    self.assertEqual(len(current['cases']), 3)
                    self.assertEqual(current['cases'][0], previous['cases'][0])
                    self.assertEqual(current['cases'][1]['diagnostics']['context_artifact'],
                                     previous['cases'][1]['diagnostics']['context_artifact'])
                    self.assertEqual(current['memories'][0]['ingestion']['construction_action'], 'frozen_reuse')
                    self.assertEqual(current['memories'][0]['ingestion']['memory_llm_calls'], 0)
                    recording.validate(current)
                    # Another resume of a fully judged run must make no paid calls.
                    response = app.app.test_client().post(f'/api/benchmarks/{run_id}/resume', json={})
                    self.assertEqual(response.status_code, 202, response.json)
                    self.assertEqual(len(fake.calls), 3)
                    self.assertEqual(read_json(path_for(directory, run_id))['resume_count'], 2)

    def test_mislabeled_compaction_report_resumes_using_frozen_tokenizer(self):
        previous = self.failed_run()
        previous['tokenizer'] = dict(id=Benchmark.MODEL_NAME, revision=Benchmark.TOKENIZER_REVISION)
        previous['tokenizer_revision'] = Benchmark.TOKENIZER_REVISION
        previous['code_identity']['source_files'].update({
            'src/Benchmark.py': 'b82f0a6b35248043e080bcc2e5917079c4f55f97a29a6be311d081be8b1fdc34',
            'src/CompactionAnalysis.py': 'ebe493910f611f48bc6874f90590024507a7b9c78b9e2950555e69f323f7c958'})
        previous['code_identity']['source_sha256'] = digest(previous['code_identity']['source_files'])
        resumed = Benchmark.BenchmarkJob.resume(dataset(), previous)
        self.assertEqual(resumed._resume_tokenizer, FakeTokenizer.identity)
        with patch.object(Benchmark, 'get_benchmark_tokenizer', side_effect=AssertionError('unexpected MiniLM load')), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=FakeTokenizer()), \
             patch.object(Compaction, 'call_api', side_effect=AssertionError('must reuse frozen memory')), \
             patch.object(Benchmark, 'client', FakeOpenAIClient('Rome')), \
             patch.object(Benchmark, 'judge_answer', return_value=(json.loads(judgment(1)), .01, 7)):
            resumed.run()
        self.assertEqual(resumed.result['status'], 'completed', resumed.result.get('error'))
        self.assertEqual(resumed.result['tokenizer'], FakeTokenizer.identity)
        self.assertEqual(resumed.result['tokenizer_revision'], FakeTokenizer.identity['revision'])
        self.assertEqual(resumed.result['cases'][0], previous['cases'][0])
        self.assertEqual(resumed.result['memories'][0]['ingestion']['construction_action'], 'frozen_reuse')

    def test_mixed_history_reuses_legacy_memory_and_builds_new_memory_with_provider(self):
        legacy, provider = FakeTokenizer(), FakeTokenizer()
        legacy.identity = dict(id=Benchmark.MODEL_NAME, revision=Benchmark.TOKENIZER_REVISION,
                               artifact_sha256='legacy')
        provider.identity = dict(id='deepseek-flash', revision=Compaction.PROVIDER_TOKENIZER_REVISION,
                                 artifact_sha256='provider')
        data = dataset()
        data.append(deepcopy(data[0]))
        data[1]['sample_id'] = 'two'
        previous = self.failed_run(tokenizer=legacy, data=data)
        # A later failed provider attempt must not invalidate the reusable
        # legacy state or select its tokenizer for a fresh conversation.
        previous['previous_ingestions'] = [dict(module='compaction', sample_id='two',
            formation_complete=False, error='incomplete attempt',
            memory=dict(config=dict(tokenizer=provider.identity), compaction_events=[]))]
        resumed = Benchmark.BenchmarkJob.resume(data, previous)
        with patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=legacy), \
             patch.object(Benchmark, 'get_provider_tokenizer', return_value=provider), \
             patch.object(Compaction, 'call_api', return_value=('Rome.', 0, 7)) as compressor, \
             patch.object(Benchmark, 'client', FakeOpenAIClient('Rome')), \
             patch.object(Benchmark, 'judge_answer', return_value=(json.loads(judgment(1)), .01, 7)):
            resumed.run()
        result = resumed.result
        self.assertEqual(result['status'], 'completed', result.get('error'))
        self.assertEqual(result['cases'][0], previous['cases'][0])
        memories = {str(m['sample_id']): m for m in result['memories']}
        self.assertEqual(memories['one']['memory']['config']['tokenizer'], legacy.identity)
        self.assertEqual(memories['one']['ingestion']['construction_action'], 'frozen_reuse')
        self.assertEqual(memories['two']['memory']['config']['tokenizer'], provider.identity)
        self.assertEqual(compressor.call_count, 1)
        self.assertIsNone(result['tokenizer'])
        self.assertEqual(len(result['tokenizers']), 2)
        for case in result['cases']:
            expected = legacy.identity if case['sample_id'] == 'one' else provider.identity
            self.assertEqual(case['diagnostics']['tokenizer'], expected)
        recording.validate(result)
        # The mixed report itself remains resumable once all work is complete.
        Benchmark.BenchmarkJob.resume(data, result)

    def test_resume_rejects_tokenizer_that_disagrees_with_frozen_counts(self):
        previous = self.failed_run()
        previous['tokenizer'] = dict(id='wrong-tokenizer', revision='wrong')
        with self.assertRaisesRegex(ValueError, 'tokenizer disagrees'):
            Benchmark.BenchmarkJob.resume(dataset(), previous)

    def test_sole_legacy_history_uses_provider_for_fresh_work_in_both_workers(self):
        legacy, provider = FakeTokenizer(), FakeTokenizer()
        legacy.identity = dict(id=Benchmark.MODEL_NAME, revision=Benchmark.TOKENIZER_REVISION,
                               artifact_sha256='legacy')
        provider.identity = dict(id='deepseek-flash', revision=Compaction.PROVIDER_TOKENIZER_REVISION,
                                 artifact_sha256='provider')
        data = dataset()
        data.append(deepcopy(data[0]))
        data[1]['sample_id'] = 'two'
        previous = self.failed_run(tokenizer=legacy, data=data)
        for detached in (False, True):
            with self.subTest(detached=detached), tempfile.TemporaryDirectory() as directory:
                resumed = Benchmark.BenchmarkJob.resume(data, previous)
                with patch.object(Benchmark, 'get_benchmark_tokenizer', return_value=legacy), \
                     patch.object(Benchmark, 'get_provider_tokenizer', return_value=provider), \
                     patch.object(Compaction, 'call_api', return_value=('Rome.', 0, 7)) as compressor, \
                     patch.object(Benchmark, 'client', FakeOpenAIClient('Rome')), \
                     patch.object(Benchmark, 'judge_answer', return_value=(json.loads(judgment(1)), .01, 7)):
                    if detached:
                        run_id = resumed.result['run_id']
                        atomic_json(path_for(directory, run_id, '.input.json'),
                                    dict(dataset=data, snapshot=resumed.snapshot()))
                        BenchmarkWorker.run_worker(directory, run_id)
                        result = read_json(path_for(directory, run_id))
                    else:
                        resumed.run()
                        result = resumed.result
                self.assertEqual(result['status'], 'completed', result.get('error'))
                memories = {m['sample_id']: m for m in result['memories']}
                self.assertEqual(memories['one']['memory']['config']['tokenizer'], legacy.identity)
                self.assertEqual(memories['two']['memory']['config']['tokenizer'], provider.identity)
                self.assertEqual(compressor.call_count, 1)
                self.assertEqual(result['cases'][0], previous['cases'][0])

    def test_incomplete_legacy_artifacts_are_never_selected_for_reuse(self):
        job = Benchmark.BenchmarkJob(dataset(), dict(module='compaction'))
        complete = dict(sample_id='one', formation_complete=True, error=None,
                        compaction_artifact=dict(sha256='complete'))
        partial = dict(sample_id='two', formation_complete=False, error=None,
                       compaction_artifact=dict(sha256='partial'))
        for detached in (False, True):
            with self.subTest(detached=detached), tempfile.TemporaryDirectory() as directory:
                report = deepcopy(job.result)
                report.pop('recording')
                report['recording_contract'] = dict(version=0)
                report['previous_ingestions'], report['memories'] = [complete], [partial]
                if detached:
                    atomic_json(path_for(directory, report['run_id'], '.input.json'),
                                dict(dataset=dataset(), snapshot=report))
                    captured = []
                    with patch.object(Benchmark.BenchmarkJob, 'run', lambda worker: captured.append(worker)):
                        BenchmarkWorker.run_worker(directory, report['run_id'])
                    resumed = captured[0]
                else:
                    resumed = Benchmark.BenchmarkJob.resume(dataset(), report)
                self.assertEqual(set(resumed._compaction_cache), {'one'})
                self.assertNotIn('two', resumed._compaction_cache)

    def test_terminal_detached_worker_must_release_lease_before_resume(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(app, 'RUN_STORE', directory), \
             patch.object(app, 'jobs', {}), patch.object(app, '_history_index', None):
            previous = self.failed_run(True)
            previous['worker'] = dict(mode='detached')
            run_id = previous['run_id']
            atomic_json(path_for(directory, run_id), previous)
            lease = Lease(path_for(directory, run_id, '.lease'))
            try:
                with patch.object(Benchmark.BenchmarkJob, 'resume') as resume:
                    response = app.app.test_client().post(f'/api/benchmarks/{run_id}/resume', json={})
                self.assertEqual(response.status_code, 409, response.json)
                self.assertIn('still finishing', response.json['error'])
                resume.assert_not_called()
            finally:
                lease.close()

    def test_code_compatibility_allows_checkpoint_repairs_but_rejects_algorithm_changes(self):
        original = self.failed_run()
        for source, compatible in (('src/BenchmarkStore.py', True), ('src/Benchmark.py', False),
                                   ('src/Compaction.py', False)):
            previous = deepcopy(original)
            previous['code_identity']['source_files'][source] = 'older-version'
            previous['code_identity']['source_sha256'] = digest(previous['code_identity']['source_files'])
            with self.subTest(source=source):
                if compatible:
                    Benchmark.BenchmarkJob.resume(dataset(), previous)
                else:
                    with self.assertRaisesRegex(ValueError, 'code_identity'):
                        Benchmark.BenchmarkJob.resume(dataset(), previous)

    def test_unrelated_sources_are_excluded_only_for_locomo(self):
        current = dict(protocol_version=Benchmark.PROTOCOL_VERSION, code_identity=code_identity())
        for protocol in (Benchmark.PROTOCOL_VERSION, 'longmemeval-kai3-v1', None):
            for source in ('src/LongMemEval.py', 'tools/longmemeval.py',
                           'src/UnknownRunner.py', 'tools/new_analysis.py',
                           'src/CampaignAnalysis.py', 'requirements-test.txt'):
                for change in ('added', 'edited', 'removed'):
                    previous, target = deepcopy(current), deepcopy(current)
                    previous['protocol_version'] = target['protocol_version'] = protocol
                    old_files = previous['code_identity']['source_files']
                    new_files = target['code_identity']['source_files']
                    old_files[source], new_files[source] = 'older-version', 'newer-version'
                    if change == 'added':
                        del old_files[source]
                    elif change == 'removed':
                        del new_files[source]
                    for report in (previous, target):
                        report['code_identity']['source_sha256'] = digest(report['code_identity']['source_files'])
                    before = deepcopy(previous)
                    with self.subTest(protocol=protocol, source=source, change=change):
                        if protocol == Benchmark.PROTOCOL_VERSION:
                            recording.check_compatibility(previous, target)
                        else:
                            with self.assertRaises(ValueError) as raised:
                                recording.check_compatibility(previous, target)
                            self.assertIn(source, str(raised.exception))
                        self.assertEqual(previous, before)

    def test_source_mismatch_names_files_and_keeps_shared_code_strict(self):
        current = dict(protocol_version=Benchmark.PROTOCOL_VERSION, code_identity=code_identity())
        for source in ('src/Compaction.py', 'src/Benchmark.py', 'src/API.py',
                       'src/MemoryFactory.py', 'src/RequestPolicy.py', 'src/ProviderClient.py',
                       'src/ResultAnalysis.py', 'src/AuditProvenance.py', 'requirements.txt'):
            previous = deepcopy(current)
            previous['code_identity']['source_files'][source] = 'changed-source'
            previous['code_identity']['source_sha256'] = digest(previous['code_identity']['source_files'])
            with self.subTest(source=source), self.assertRaises(ValueError) as raised:
                recording.check_compatibility(previous, current)
            self.assertIn('matching code_identity', str(raised.exception))
            self.assertIn(source, str(raised.exception))

    def test_line_endings_do_not_change_execution_but_provenance_is_preserved(self):
        current = dict(protocol_version=Benchmark.PROTOCOL_VERSION, code_identity=code_identity())
        previous = deepcopy(current)
        for source in ('src/Benchmark.py', 'src/Compaction.py', 'src/API.py',
                       'src/MemoryFactory.py', 'src/ProviderClient.py', 'requirements.txt'):
            normalized = Path(source).read_bytes().replace(b'\r\n', b'\n')
            previous['code_identity']['source_files'][source] = hashlib.sha256(normalized).hexdigest()
            current['code_identity']['source_files'][source] = hashlib.sha256(normalized.replace(b'\n', b'\r\n')).hexdigest()
        for report in (previous, current):
            report['code_identity']['source_sha256'] = digest(report['code_identity']['source_files'])
        before = deepcopy(previous), deepcopy(current)
        recording.check_compatibility(previous, current)
        self.assertEqual((previous, current), before)

    def test_scoped_comparison_rejects_missing_dependencies_and_corrupt_inventory(self):
        current = dict(protocol_version=Benchmark.PROTOCOL_VERSION, code_identity=code_identity())
        for side in ('previous', 'current', 'both'):
            previous, target = deepcopy(current), deepcopy(current)
            for name, report in (('previous', previous), ('current', target)):
                if side in (name, 'both'):
                    del report['code_identity']['source_files']['src/API.py']
                    report['code_identity']['source_sha256'] = digest(report['code_identity']['source_files'])
            with self.subTest(side=side), self.assertRaisesRegex(ValueError, 'src/API.py'):
                recording.check_compatibility(previous, target)
        previous = deepcopy(current)
        previous['code_identity']['source_files']['tools/unrelated.py'] = 'unverified'
        with self.assertRaisesRegex(ValueError, 'valid code_identity'):
            recording.check_compatibility(previous, current)

    def test_scope_follows_new_transitive_lazy_imports_and_runtime_requirements(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'src').mkdir()
            files = {
                'src/Benchmark.py': 'def run():\n    from NewHelper import run\n',
                'src/NewHelper.py': 'import API\n',
                'src/API.py': 'from NewHelper import run\n',  # Cycle is safe.
                'src/Unrelated.py': 'raise AssertionError("never execute imports")\n',
                'requirements.txt': '-r requirements-runtime.txt\n',
                'requirements-runtime.txt': 'openai\n',
                'requirements-test.txt': 'pytest\n',
            }
            for name, source in files.items():
                (root / name).write_text(source, encoding='utf-8')
            expected = set(files) - {'src/Unrelated.py', 'requirements-test.txt'}
            self.assertEqual(set(recording._locomo_execution_sources(set(files), root)), expected)
            (root / 'src/API.py').unlink()
            with self.assertRaisesRegex(ValueError, 'src/API.py'):
                recording._locomo_execution_sources(set(files), root)

    def test_dynamic_imports_fall_back_to_full_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'src').mkdir()
            files = {'src/Benchmark.py': '__import__(selected_module)\n',
                     'src/Plugin.py': '', 'requirements.txt': ''}
            for name, source in files.items():
                (root / name).write_text(source, encoding='utf-8')
            self.assertEqual(set(recording._locomo_execution_sources(set(files), root)), set(files))

    def test_old_retry_policies_cannot_resume_under_new_priority_policy(self):
        original = self.failed_run()
        for source_hash in ('a4917866f7b34aa71a46bc950e865952bb9e675f9c7da3ee5ccd6136703ec59c',
                            '59704562330ce5964a184878a79cbe9e2e092b2cdc3923821ca44649c3e0c9eb',
                            '3f506d0400fbec50b78180e5ed4f032a80ef082ecdb3d9a0708f0674e37a7e80',
                            'e912777b15604cff3cd4133344ca76ba0ac9a04232850a5a7012af54d715c737',
                            'd0a32b336185a1b568a3d5743813519dbae9ebd167eeb0a9e6693430e79953d6',
        '3140efee0231b88cca5d29ad4422b3e02cc2ca68b768fca2075dc1305d04c29d',
        'b8387bfaf0c3c37e8fffe74be958f6744f91b6b007e117a29317bb385a59d95c',
                            '45b40b2412d0514983a9364aa1f012a385029510f471adb5b83345d601debdbd',
                            'b3d53abd2b8d5751b263d85118a13697d84d6ed6cd0a69fc2ba31515766b5234',
                            '081b437c33667986e0287977130e1d3b07fbe5ed58fe59edb78c3b3a13f930c6',
                            'beb160157b02bbb0a8437e2b461a8669a7afb735b52ee9a2f78f7ad576dc7968',
                            'c2c68668e43e1f284ef1fba9899d5bdea869713dfb855bc4bb5082d0cef50ff4',
                            '83392d9b0b1edf6b0e346c7b7f4e4ee899201c77c5c770505a2b390cb6907c58',
                            '9ef838809c8bd98c2b7c6594194b4d92da6665b4c6052675cb97d2e7f5c1f006',
                            'ac4b04a8bc3a9a3f6662aaacb8f350d3fb538337ff0259728af3da116e2f75fc',
                            '6735d9ad8032da582d5dc3500ed7e0887fbfc4c863bf7162e1acd32d86ec9de6',
                            '33fd106f6b675cd7c4cf57dd457b2f8d6b32159f3b5b8225ef35a10c8691797f',
                            '4ca452740783e47a618ff0df62ee55408ed770ce2b90c42262f37bc378e204cf',
                            '050e65b4130330c206652b223830d6df01583bc661f6dab612b82188f599b66d',
                            '0817afe2c052a2f15e84b853abfb01f648cbd9f839073a4b6c5f9902fa7b708b',
                            '806b501be6a070e76b0e61305bb71a08c263de9d192a4c543217dab343e8b61b',
                            'dcc31c2125d290ecaecd44e62d2191f876c9a372855576a917fba5d0ed552d8a',
                            '00b856ed9357722387d9ef3191b587e29ef68539c7f4ef7778baaa5b1f2031a6'):
            previous = deepcopy(original)
            previous['code_identity']['source_files']['src/Compaction.py'] = source_hash
            previous['code_identity']['source_sha256'] = digest(previous['code_identity']['source_files'])
            before = deepcopy(previous)
            with self.subTest(source_hash=source_hash), self.assertRaisesRegex(ValueError, 'code_identity'):
                Benchmark.BenchmarkJob.resume(dataset(), previous)
            self.assertEqual(previous, before)

    def test_terminal_thread_must_finish_before_resume(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(app, 'RUN_STORE', directory), \
             patch.object(app, 'jobs', {}), patch.object(app, '_history_index', None):
            previous = self.failed_run()
            job = Benchmark.BenchmarkJob.restore(previous)
            job._thread = Mock()
            job._thread.is_alive.return_value = True
            app.jobs[previous['run_id']] = job
            with patch.object(Benchmark.BenchmarkJob, 'resume') as resume:
                response = app.app.test_client().post(f"/api/benchmarks/{previous['run_id']}/resume", json={})
            self.assertEqual(response.status_code, 409, response.json)
            resume.assert_not_called()

    def test_validate_only_checks_disk_resume_without_starting_or_overwriting_run(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(app, 'RUN_STORE', directory), \
             patch.object(app, 'jobs', {}), patch.object(app, '_history_index', None):
            previous = self.failed_run()
            run_id = previous['run_id']
            snapshot = path_for(directory, run_id)
            atomic_json(snapshot, previous)
            atomic_json(path_for(directory, run_id, '.input.json'), dict(dataset=dataset(), snapshot=previous))
            before = snapshot.read_bytes()
            with patch.object(app, 'start_benchmark') as start:
                response = app.app.test_client().post(f'/api/benchmarks/{run_id}/resume', json={'validate_only': True})
            self.assertEqual(response.status_code, 200, response.json)
            self.assertTrue(response.json['resumable'])
            self.assertEqual(response.json['saved_cases'], 2)
            start.assert_not_called()
            self.assertEqual(snapshot.read_bytes(), before)
            self.assertEqual(app.jobs[run_id].result['status'], 'failed')


if __name__ == '__main__':
    unittest.main()
