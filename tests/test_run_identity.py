"""Offline setup matching, creation preflight, and portable result identities."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import tracemalloc
from unittest.mock import patch

sys.path.insert(0, 'src')
os.environ.setdefault('DEEPSEEK_API_KEY', 'test-only')
import app
from Benchmark import BenchmarkJob
from BenchmarkHistory import summarize
from RunIdentity import setup_fingerprint, read_metadata, result_identity


def dataset():
    return [dict(sample_id='one', conversation={'session_1': [
        dict(speaker='Alice', text='I live in Rome.', dia_id='D1:1')]},
        qa=[dict(question='Where?', answer='Rome', category=4),
            dict(question='Who?', answer='Alice', category=1)])]


class RunIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name, value in [('RUN_STORE', self.root/'runs'), ('RESULT_LIBRARY', self.root/'results'),
                            ('jobs', {}), ('_history_index', None), ('result_identity_cache', {})]:
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        app.RUN_STORE.mkdir()
        app.RESULT_LIBRARY.mkdir()
        self.client = app.app.test_client()
        self.job = BenchmarkJob(dataset(), dict(module='sliding_window'))
        self.job.result.update(status='completed', updated_at=100)

    def test_matching_ignores_execution_identity_but_detects_setup_changes(self):
        original = self.job.result
        fingerprint = setup_fingerprint(original)
        self.assertTrue(fingerprint)
        repeat = deepcopy(original)
        repeat.update(run_id='another', updated_at=200, cases=[dict(prediction='different')])
        repeat['config'].update(background=True, review_memory=True, question_workers=8)
        self.assertEqual(setup_fingerprint(repeat), fingerprint)
        for key in ('dataset_hash', 'question_manifest_hash', 'answer_model', 'judge_model',
                    'answer_prompt_hash', 'judge_prompt_hash', 'protocol_version'):
            with self.subTest(key=key):
                changed = deepcopy(original)
                changed[key] = 'changed'
                self.assertNotEqual(setup_fingerprint(changed), fingerprint)
        for key, value in [('window_size', 7), ('modules', ['summarization']),
                           ('memory_context_tokens', 999)]:
            changed = deepcopy(original)
            changed['config'][key] = value
            self.assertNotEqual(setup_fingerprint(changed), fingerprint)
        changed = deepcopy(original)
        changed['answer_settings']['max_tokens'] += 1
        self.assertNotEqual(setup_fingerprint(changed), fingerprint)
        del changed['judge_prompt_hash']
        self.assertIsNone(setup_fingerprint(changed))
        self.assertIsNone(setup_fingerprint({'config': {}}))
        mixed_tokenizers = deepcopy(original)
        mixed_tokenizers['tokenizer_revision'] = None
        self.assertIsNone(setup_fingerprint(mixed_tokenizers))
        self.assertEqual(summarize(original)['setup_fingerprint'], fingerprint)

    def test_metadata_extraction_handles_escaped_strings_and_nested_payloads(self):
        original = deepcopy(self.job.result)
        original['recording'] = {'nested': [{'run_id':'wrong', 'payload':'quotes " \\ and braces } ] { [ 測試'}]}
        original['config']['nested'] = {'text':'escaped " : , } and \\'}
        for indent in (None, 2):
            path = app.RESULT_LIBRARY/'metadata.json'
            path.write_text(json.dumps(original, indent=indent, ensure_ascii=False), encoding='utf-8-sig')
            self.assertEqual(result_identity(read_metadata(path)), result_identity(original))
        for content in ('', '[]', '{"cases":{}}', '{"cases":[]} trailing', '{"cases":[', '{"cases":[],"config":"unterminated}'):
            path.write_text(content, encoding='utf-8')
            with self.subTest(content=content), self.assertRaises(ValueError):
                read_metadata(path)

    def test_metadata_skips_large_archive_without_allocating_its_contents(self):
        path = app.RESULT_LIBRARY/'large.json'
        with path.open('wb') as output:
            output.write(b'{"recording":{"payload":"')
            for _ in range(8):
                output.write(b'x' * (1024 * 1024))
            output.write(b'"},"cases":[],"run_id":"after-archive"}')
        tracemalloc.start()
        try:
            metadata = read_metadata(path)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(metadata['run_id'], 'after-archive')
        self.assertLess(peak, 1024 * 1024)

    def test_preflight_and_creation_guard_never_start_a_worker_without_repeat_choice(self):
        app.jobs[self.job.result['run_id']] = self.job
        body = dict(dataset=dataset(), options=dict(module='sliding_window'))
        with patch.object(app, 'start_benchmark') as start:
            checked = self.client.post('/api/benchmarks/check-duplicates', json=body)
            self.assertEqual(checked.status_code, 200)
            self.assertEqual([r['run_id'] for r in checked.json['runs']], [self.job.result['run_id']])
            start.assert_not_called()
            blocked = self.client.post('/api/benchmarks', json={**body, 'check_duplicates': True})
            self.assertEqual(blocked.status_code, 409)
            self.assertEqual(blocked.json['code'], 'duplicate_setup')
            start.assert_not_called()
            allowed = self.client.post('/api/benchmarks', json={**body,
                'check_duplicates': True, 'allow_duplicate_setup': True})
            self.assertEqual(allowed.status_code, 202)
            start.assert_called_once()
        self.assertEqual(list(app.RUN_STORE.iterdir()), [])

    def test_saved_run_matches_include_ids_and_legacy_unknowns(self):
        app.jobs[self.job.result['run_id']] = self.job
        repeat = BenchmarkJob(dataset(), dict(module='sliding_window'))
        repeat.result['status'] = 'failed'
        app.jobs[repeat.result['run_id']] = repeat
        legacy = BenchmarkJob(dataset(), dict(module='sliding_window'))
        legacy.result.pop('dataset_hash')
        legacy.result['status'] = 'completed'
        app.jobs[legacy.result['run_id']] = legacy
        rows = {r['run_id']: r for r in self.client.get('/api/benchmarks').json['runs']}
        self.assertEqual(rows[self.job.result['run_id']]['same_setup_run_ids'], [repeat.result['run_id']])
        self.assertEqual(rows[legacy.result['run_id']]['same_setup_run_ids'], [])
        self.assertIsNone(rows[legacy.result['run_id']]['setup_fingerprint'])

    def test_result_identities_include_saved_runs_for_cross_workspace_matching(self):
        app.jobs[self.job.result['run_id']] = self.job
        original = deepcopy(self.job.result)
        original.pop('judge_prompt_hash')
        (app.RESULT_LIBRARY/'legacy-export.json').write_text(json.dumps(original), encoding='utf-8')
        result = self.client.get('/api/results/identities', query_string={'path': 'legacy-export.json'}).json
        self.assertEqual(result['saved_runs'][0]['run_id'], original['run_id'])
        self.assertEqual(result['saved_runs'][0]['setup_fingerprint'], setup_fingerprint(self.job.result))
        self.assertEqual(result['identities']['legacy-export.json']['run_id'], original['run_id'])
        self.assertIsNone(result['identities']['legacy-export.json']['setup_fingerprint'])
        self.assertNotIn('cases', result['saved_runs'][0])

    def test_result_metadata_survives_rename_refresh_and_missing_original(self):
        original = deepcopy(self.job.result)
        for name in ('a.json', 'b.json'):
            (app.RESULT_LIBRARY/name).write_text(json.dumps(original), encoding='utf-8')
        (app.RESULT_LIBRARY/'bad.json').write_text('bad', encoding='utf-8')
        before = (app.RESULT_LIBRARY/'a.json').read_bytes()
        app.jobs[original['run_id']] = self.job
        response = self.client.get('/api/results/identities').json
        self.assertIn(original['run_id'], response['saved_run_ids'])
        self.assertEqual(response['identities']['a.json']['setup_fingerprint'],
                         response['identities']['b.json']['setup_fingerprint'])
        self.assertIsNone(response['identities']['bad.json']['setup_fingerprint'])
        one = self.client.get('/api/results/identities', query_string={'path':'a.json'}).json
        self.assertEqual(list(one['identities']), ['a.json'])
        self.assertIn(str(app.RESULT_LIBRARY/'b.json'), app.result_identity_cache)
        self.assertEqual(self.client.get('/api/results/identities', query_string={'path':'../outside.json'}).status_code, 404)
        self.assertEqual(self.client.get('/api/results').json['sizes']['a.json'], len(before))
        self.assertEqual((app.RESULT_LIBRARY/'a.json').read_bytes(), before)
        self.assertEqual(self.client.post('/api/results/rename', json={'path':'a.json','name':'renamed.json'}).status_code, 200)
        changed = deepcopy(original)
        changed['config']['window_size'] = 7
        (app.RESULT_LIBRARY/'b.json').write_text(json.dumps(changed), encoding='utf-8')
        app.jobs.clear()
        refreshed = self.client.get('/api/results/identities').json
        self.assertNotIn('a.json', refreshed['identities'])
        self.assertNotEqual(refreshed['identities']['renamed.json']['setup_fingerprint'],
                            refreshed['identities']['b.json']['setup_fingerprint'])
        self.assertEqual(refreshed['saved_run_ids'], [])
        self.assertEqual(self.client.get('/api/results/file?path=renamed.json').status_code, 200)
        self.assertEqual(self.client.get('/benchmark?result=renamed.json&embedded=1').status_code, 200)


if __name__ == '__main__':
    unittest.main()
