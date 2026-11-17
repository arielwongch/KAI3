"""Offline web lifecycle tests; never send provider requests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import app
from BenchmarkStore import Lease, atomic_json, path_for, read_json
from LongMemEvalWorker import run_worker
from LongMemEvalWeb import state, launch
from benchmark_helpers import FakeTokenizer
import test_longmemeval as fixtures


class LongMemEvalWebTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_root = self.root / 'data'
        self.store = self.root / 'runs'
        self.data_root.mkdir()
        self.store.mkdir()
        atomic_json(self.data_root / 'longmemeval_s_cleaned.json', fixtures.dataset())
        self.config = patch.dict(app.app.config, LONGMEMEVAL_DATA=self.data_root, LONGMEMEVAL_STORE=self.store)
        self.config.start()
        self.addCleanup(self.config.stop)
        self.client = app.app.test_client()

    def create(self, **overrides):
        payload = dict(variant='s_cleaned', dataset_revision='fixture', scope='smoke',
                       condition=dict(module='sliding_window', max_stored_entries=10), evaluate=False)
        payload.update(overrides)
        with patch('LongMemEvalWeb.launch') as launch:
            response = self.client.post('/api/longmemeval/runs', json=payload)
        self.assertEqual(response.status_code, 202, response.json)
        self.assertEqual(launch.call_count, 1)
        return response.json['id']

    def test_page_navigation_assets_and_local_dataset(self):
        for url in ('/', '/chat', '/benchmark', '/longmemeval'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'/longmemeval', response.data)
        for url in ('/longmemeval.js', '/longmemeval.css'):
            with self.client.get(url) as response:
                self.assertEqual(response.status_code, 200)
        html = self.client.get('/longmemeval').get_data(as_text=True)
        for component in ('benchmark-form', 'architecture-grid', 'setup-section',
                          'run-progress-view', 'report-header', 'metric-grid', 'report-table'):
            self.assertIn(component, html)
        self.assertNotIn('/compare.css', html)
        self.assertIn('aria-label="Saved LongMemEval runs"', html)
        self.assertEqual(self.client.get('/LongMemEvalWorker.py').status_code, 404)
        values = self.client.get('/api/longmemeval/datasets').json['datasets']
        self.assertEqual([v['available'] for v in values], [True, False, False])

    def test_fixed_baseline_freezes_ids_and_rejects_changed_dataset(self):
        from LongMemEvalWeb import baseline_selection
        baseline = baseline_selection()
        self.assertEqual(len(baseline['selected_ids']), 100)
        self.assertEqual(len(set(baseline['selected_ids'])), 100)
        self.assertEqual(baseline['abstention_count'], 12)
        self.assertEqual(len(baseline['by_question_type']), 6)
        fixture = dict(baseline, selected_ids=['q1'], dataset_revision='fixture',
                       source_file_sha256='different-source-file')
        with patch('LongMemEvalWeb.baseline_selection', return_value=fixture):
            run_id = self.create(scope='baseline100', question_ids=['ignored'])
        config = read_json(path_for(self.store, run_id, '.web.json'))
        self.assertEqual(config['question_ids'], ['q1'])
        self.assertEqual(config['selection_source_sha256'], 'different-source-file')
        with patch('Compaction.get_provider_tokenizer') as tokenizer:
            run_worker(self.store, self.data_root, run_id)
        tokenizer.assert_not_called()
        value = state(self.store, run_id)
        self.assertEqual(value['status'], 'failed')
        self.assertIn('frozen baseline', value['error'])
        with patch('LongMemEvalWeb.launch') as launch:
            response = self.client.post('/api/longmemeval/runs', json=dict(
                variant='s_cleaned', dataset_revision='wrong-revision', scope='baseline100'))
        self.assertEqual(response.status_code, 400)
        launch.assert_not_called()

    def test_reduced_baseline_and_pilot_use_fixed_ids_without_importing_old_results(self):
        from LongMemEvalWeb import baseline_selection
        baseline = baseline_selection(50)
        pilot = baseline_selection(5)
        self.assertEqual(len(baseline['selected_ids']), 50)
        self.assertEqual(baseline['abstention_count'], 8)
        self.assertEqual(len(baseline['by_question_type']), 6)
        self.assertEqual(len(pilot['selected_ids']), 5)
        self.assertTrue(set(pilot['selected_ids']) <= set(baseline['selected_ids']))
        self.assertTrue(set(baseline['selected_ids']) <= set(baseline_selection(100)['selected_ids']))
        for scope, manifest in (('baseline50', baseline), ('pilot5', pilot)):
            with self.subTest(scope=scope):
                run_id = self.create(scope=scope, dataset_revision=manifest['dataset_revision'])
                config = read_json(path_for(self.store, run_id, '.web.json'))
                self.assertEqual(config['question_ids'], manifest['selected_ids'])
                self.assertEqual(config['scope'], scope)
                self.assertFalse(path_for(self.store, run_id).exists())
                atomic_json(path_for(self.store, run_id, '.status.json'),
                            dict(id=run_id, status='failed', updated_at=0, config=config))

    def test_rejects_invalid_configuration_before_spawning(self):
        for payload in ({'variant':'../private'}, {'variant':[]}, {'dataset_revision':''},
                        {'dataset_revision':'v1','condition':{'module':[]}},
                        {'dataset_revision':'v1', 'condition':{'module':'compaction','retain_percent':0}},
                        {'dataset_revision':'v1','repeat':True},
                        {'dataset_revision':'v1','scope':'custom','question_ids':['q1','q1']},
                        {'dataset_revision':'v1','variant':'m_cleaned'}):
            with self.subTest(payload=payload), patch('LongMemEvalWeb.launch') as launch:
                response = self.client.post('/api/longmemeval/runs', json=payload)
                self.assertEqual(response.status_code, 400, response.json)
                launch.assert_not_called()

    def test_worker_answers_exports_and_resume_reuses_frozen_work(self):
        run_id = self.create()
        helper = fixtures.LongMemEvalTests()
        with patch('Compaction.get_provider_tokenizer', return_value=FakeTokenizer()), \
                patch('LongMemEval.direct_answer', side_effect=helper.answer) as answer:
            run_worker(self.store, self.data_root, run_id)
            self.assertEqual(answer.call_count, 1)
        value = self.client.get('/api/longmemeval/runs/' + run_id).json
        self.assertEqual(value['status'], 'completed')
        self.assertFalse(value['active'])
        self.assertEqual(value['cases'][0]['prediction'], 'Hong Kong')
        exported = self.client.get(f'/api/longmemeval/runs/{run_id}/predictions')
        self.assertEqual(json.loads(exported.data), dict(question_id='q1', hypothesis='Hong Kong'))
        with patch('LongMemEvalWeb.launch'):
            self.assertEqual(self.client.post(f'/api/longmemeval/runs/{run_id}/resume').status_code, 409)
        with patch('Compaction.get_provider_tokenizer', return_value=FakeTokenizer()), \
                patch('LongMemEval.direct_answer') as answer:
            run_worker(self.store, self.data_root, run_id)
            answer.assert_not_called()

    def completed_run(self):
        run_id = self.create()
        helper = fixtures.LongMemEvalTests()
        with patch('Compaction.get_provider_tokenizer', return_value=FakeTokenizer()), \
                patch('LongMemEval.direct_answer', side_effect=helper.answer):
            run_worker(self.store, self.data_root, run_id)
        return run_id

    def test_saved_settings_progress_and_resume_eligibility(self):
        run_id = self.completed_run()
        value = self.client.get('/api/longmemeval/runs').json['runs'][0]
        self.assertEqual(value['config']['condition']['memory_context_tokens'], 10000)
        self.assertEqual(value['config']['condition']['max_output_tokens'], 8192)
        self.assertEqual(value['selected_question_ids'], ['q1'])
        self.assertEqual(value['progress'], dict(completed=1,total=1,percent=100))
        self.assertFalse(value['resumable'])
        self.assertTrue(value['exportable'])
        self.assertTrue(value['deletable'])
        self.assertNotIn('cases', value)
        with patch('LongMemEvalWeb.launch') as launch:
            self.assertEqual(self.client.post(f'/api/longmemeval/runs/{run_id}/resume').status_code, 409)
            launch.assert_not_called()

    def test_report_export_is_portable_and_protects_download(self):
        import ExperimentRecording as R
        run_id = self.completed_run()
        response = self.client.get(f'/api/longmemeval/runs/{run_id}/export')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(state(self.store, run_id)['deletable'])
        self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 409)
        report = json.loads(response.data)
        response.close()
        self.assertEqual(report['recording']['layout'], 'inline-run-owned-sha256-v1')
        fixtures.validate_report(report)
        self.assertEqual(R.get(report['recording'], report['dataset_artifact']), fixtures.dataset())
        self.assertEqual(report['cases'][0]['prediction'], 'Hong Kong')
        self.assertTrue(state(self.store, run_id)['deletable'])

    def test_delete_removes_owned_files_but_preserves_dataset_and_other_runs(self):
        run_id = self.completed_run()
        other_id = self.completed_run()
        internal_id = read_json(path_for(self.store, run_id))['run_id']
        original = (self.data_root / 'longmemeval_s_cleaned.json').read_bytes()
        sentinel = self.store / (run_id + '.json.backup')
        sentinel.write_bytes(b'preserve')
        response = self.client.delete(f'/api/longmemeval/runs/{run_id}')
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json, dict(deleted=run_id))
        self.assertFalse(path_for(self.store, internal_id, '.artifacts.sqlite3').exists())
        self.assertFalse(path_for(self.store, run_id).exists())
        self.assertFalse(path_for(self.store, run_id, '.web.json').exists())
        self.assertEqual(sentinel.read_bytes(), b'preserve')
        self.assertEqual((self.data_root / 'longmemeval_s_cleaned.json').read_bytes(), original)
        self.assertEqual(self.client.get(f'/api/longmemeval/runs/{other_id}').status_code, 200)
        self.assertEqual(self.client.get(f'/api/longmemeval/runs/{run_id}').status_code, 404)
        self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 404)

    def test_delete_rejects_starting_or_held_worker_even_when_completed(self):
        run_id = self.create()
        self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 409)
        value = read_json(path_for(self.store, run_id, '.status.json'))
        value.update(status='completed', updated_at=0)
        atomic_json(path_for(self.store, run_id, '.status.json'), value)
        lease = Lease(path_for(self.store, run_id, '.json.lease'))
        try:
            self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 409)
            self.assertTrue(path_for(self.store, run_id, '.web.json').exists())
        finally:
            lease.close()

    def test_delete_failure_remains_listed_and_can_be_retried(self):
        run_id = self.completed_run()
        log = path_for(self.store, run_id, '.log')
        log.write_bytes(b'log')
        unlink = Path.unlink
        def fail(path, *args, **kwargs):
            if path == log:
                raise PermissionError('Locked log')
            return unlink(path, *args, **kwargs)
        with patch.object(Path, 'unlink', fail):
            self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 503)
        self.assertEqual(self.client.get(f'/api/longmemeval/runs/{run_id}').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 200)

    def test_delete_rejects_directories_and_shared_archives_before_removing_files(self):
        run_id = self.completed_run()
        log = path_for(self.store, run_id, '.log')
        log.mkdir()
        self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 503)
        self.assertTrue(path_for(self.store, run_id).exists())
        log.rmdir()
        report = read_json(path_for(self.store, run_id))
        atomic_json(self.store / 'shared-copy.json', dict(run_id=report['run_id'],
                    recording=dict(layout='sqlite-run-owned-sha256-v1')))
        self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 400)
        self.assertTrue(path_for(self.store, report['run_id'], '.artifacts.sqlite3').exists())

    def test_missing_status_recovers_answers_and_effective_configuration(self):
        run_id = self.completed_run()
        path_for(self.store, run_id, '.status.json').unlink()
        value = self.client.get(f'/api/longmemeval/runs/{run_id}').json
        self.assertEqual(value['cases'][0]['prediction'], 'Hong Kong')
        self.assertEqual(value['config']['condition']['memory_context_tokens'], 10000)
        self.assertTrue(value['exportable'])
        self.assertTrue(value['deletable'])

    def test_self_contained_export_in_store_does_not_block_deletion(self):
        run_id = self.completed_run()
        response = self.client.get(f'/api/longmemeval/runs/{run_id}/export')
        exported = response.data
        response.close()
        copy = self.store / 'portable-copy.json'
        copy.write_bytes(exported)
        self.assertEqual(self.client.delete(f'/api/longmemeval/runs/{run_id}').status_code, 200)
        self.assertEqual(copy.read_bytes(), exported)

    def test_single_worker_and_launch_failure(self):
        run_id = self.create()
        with patch('LongMemEvalWeb.launch') as launch:
            response = self.client.post('/api/longmemeval/runs', json={'dataset_revision':'fixture'})
            self.assertEqual(response.status_code, 400)
            launch.assert_not_called()
        atomic_json(path_for(self.store, run_id, '.status.json'), dict(id=run_id, status='failed', updated_at=0))
        with patch('LongMemEvalWeb.launch', side_effect=OSError('cannot spawn')):
            response = self.client.post('/api/longmemeval/runs', json={'dataset_revision':'fixture'})
            self.assertEqual(response.status_code, 503)
        statuses = [read_json(p)['status'] for p in self.store.glob('*.status.json')]
        self.assertEqual(statuses, ['failed', 'failed'])

    def test_stale_worker_is_resumable_and_active_worker_is_locked(self):
        run_id = self.create()
        value = read_json(path_for(self.store, run_id, '.status.json'))
        value.update(status='running', updated_at=0)
        atomic_json(path_for(self.store, run_id, '.status.json'), value)
        self.assertEqual(state(self.store, run_id)['status'], 'interrupted')
        lease = Lease(path_for(self.store, run_id, '.json.lease'))
        try:
            self.assertTrue(state(self.store, run_id)['active'])
            with patch('LongMemEvalWeb.launch') as launch:
                response = self.client.post(f'/api/longmemeval/runs/{run_id}/resume')
                self.assertEqual(response.status_code, 400)
                launch.assert_not_called()
        finally:
            lease.close()

    def test_cancel_before_execution_never_calls_provider(self):
        run_id = self.create()
        self.assertEqual(self.client.post(f'/api/longmemeval/runs/{run_id}/cancel').status_code, 200)
        with patch('Compaction.get_provider_tokenizer') as tokenizer, patch('LongMemEval.direct_answer') as answer:
            run_worker(self.store, self.data_root, run_id)
            tokenizer.assert_not_called()
            answer.assert_not_called()
        self.assertEqual(state(self.store, run_id)['status'], 'cancelled')

    def test_cancel_during_answer_preserves_answer_and_skips_judge(self):
        run_id = self.create(evaluate=True)
        helper = fixtures.LongMemEvalTests()
        def answer(*args, **kwargs):
            path_for(self.store, run_id, '.cancel').touch()
            return helper.answer(*args, **kwargs)
        with patch('Compaction.get_provider_tokenizer', return_value=FakeTokenizer()), \
                patch('LongMemEval.direct_answer', side_effect=answer), patch('LongMemEval.judge_answer') as judge:
            run_worker(self.store, self.data_root, run_id)
            judge.assert_not_called()
        value = state(self.store, run_id)
        self.assertEqual(value['status'], 'cancelled')
        self.assertEqual(value['cases'][0]['prediction'], 'Hong Kong')

    def test_dataset_failure_and_unknown_question_are_visible(self):
        run_id = self.create(scope='custom', question_ids=['missing'])
        with patch('LongMemEval.direct_answer') as answer:
            run_worker(self.store, self.data_root, run_id)
            answer.assert_not_called()
        self.assertEqual(state(self.store, run_id)['status'], 'failed')
        self.assertIn('question selection', state(self.store, run_id)['error'].lower())

    def test_real_detached_worker_reports_validation_failure_without_provider_calls(self):
        run_id = self.create(scope='custom', question_ids=['missing'])
        process = launch(self.store, run_id, self.data_root)
        try:
            self.assertEqual(process.wait(timeout=30), 0)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)
        value = state(self.store, run_id)
        self.assertFalse(value['active'])
        self.assertEqual(value['status'], 'failed')
        self.assertIn('question selection', value['error'].lower())
        self.assertFalse(path_for(self.store, run_id).exists())


if __name__ == '__main__':
    unittest.main()
