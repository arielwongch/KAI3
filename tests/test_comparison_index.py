"""Comparison summaries stay small, persistent, fresh, and separate from exports."""
from copy import deepcopy
import json
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, 'src')
os.environ.setdefault('DEEPSEEK_API_KEY', 'test-only')
import app
import ComparisonIndex
from ResultAnalysis import enrich_report


class ComparisonIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.library = self.root/'results'
        self.library.mkdir()
        for target, name, value in [(app, 'RESULT_LIBRARY', self.library),
                                    (app, 'COMPARISON_CACHE_DIR', self.root/'instance'/'comparison'),
                                    (app, 'saved_comparison_runs', lambda: ([dict(run_id='original', setup_fingerprint='same')], False))]:
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = app.app.test_client()
        self.report = dict(run_id='original', status='completed', protocol='binary',
            config=dict(modules=['question_only']),
            unused_archive='unshown-recording-' * 65536,
            cases=[dict(module='question_only', sample_id='one', category=4,
                question='Where?', prediction='Rome', correct=True,
                diagnostics=dict(memory_context_tokens=0, answer_tokens=10, judge_tokens=2,
                                 answer_seconds=1, judge_seconds=.1, total_seconds=1.1))])
        self.write('a.json', self.report)

    def write(self, name, report):
        (self.library/name).write_text(json.dumps(report), encoding='utf-8')

    def test_index_is_compact_and_preserves_displayed_metrics_and_original_export(self):
        before = (self.library/'a.json').read_bytes()
        result = self.client.get('/api/results/comparison')
        self.assertEqual(result.status_code, 200)
        compact = result.json['reports']['a.json']
        self.assertEqual(compact['comparison']['rows'], enrich_report(self.report, source_name='a.json')['comparison']['rows'])
        self.assertNotIn('cases', compact)
        self.assertNotIn('unused_archive', compact)
        self.assertNotIn('unshown-recording', result.get_data(as_text=True))
        self.assertLess(len(result.data), len(before)//20)
        self.assertEqual(result.json['saved_runs'][0]['run_id'], 'original')
        self.assertTrue(app.comparison_cache_path().is_file())
        self.assertEqual(list((self.root/'instance').rglob('*.json')), [app.comparison_cache_path()])
        self.assertEqual((self.library/'a.json').read_bytes(), before)
        self.assertEqual(self.client.get('/api/results/file?path=a.json').json['report']['unused_archive'], self.report['unused_archive'])

    def test_cache_reuses_unchanged_entries_and_rebuilds_only_changed_sources(self):
        self.write('b.json', self.report)
        self.client.get('/api/results/comparison')
        with patch.object(ComparisonIndex, 'enrich_report', side_effect=AssertionError('Full report should not be loaded')):
            self.assertEqual(self.client.get('/api/results/comparison').status_code, 200)
            self.assertEqual(self.client.get('/api/results/comparison?path=a.json').status_code, 200)
        changed = deepcopy(self.report)
        changed['cases'][0]['correct'] = False
        self.write('a.json', changed)
        with patch.object(ComparisonIndex, 'enrich_report', wraps=enrich_report) as build:
            result = self.client.get('/api/results/comparison').json
            self.assertEqual(build.call_count, 1)
        self.assertEqual(result['reports']['a.json']['comparison']['rows'][0]['overall']['accuracy_percent'], 0)
        self.assertEqual(result['reports']['b.json']['comparison']['rows'][0]['overall']['accuracy_percent'], 100)

    def test_rename_delete_and_corrupt_source_never_leave_stale_metrics(self):
        self.client.get('/api/results/comparison')
        self.client.post('/api/results/rename', json=dict(path='a.json', name='renamed.json'))
        result = self.client.get('/api/results/comparison').json
        self.assertNotIn('a.json', result['reports'])
        self.assertIn('renamed.json', result['reports'])
        (self.library/'renamed.json').write_text('invalid', encoding='utf-8')
        result = self.client.get('/api/results/comparison').json
        self.assertNotIn('renamed.json', result['reports'])
        self.assertIn('renamed.json', result['errors'])
        self.assertEqual(self.client.get('/api/results/comparison?path=renamed.json').status_code, 400)
        self.client.delete('/api/results/file?path=renamed.json')
        self.assertEqual(self.client.get('/api/results/comparison').json['reports'], {})
        self.assertEqual(json.loads(app.comparison_cache_path().read_text())['entries'], {})

    def test_import_and_enrich_can_return_compact_responses_without_changing_exports(self):
        upload = deepcopy(self.report)
        upload['unused_archive'] = 'unused payload'
        response = self.client.post('/api/results/import?compact=1', data={
            'file': (io.BytesIO(json.dumps(upload).encode()), 'uploaded.json')})
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('cases', response.json['report'])
        self.assertNotIn('unused_archive', response.json['report'])
        self.assertEqual(json.loads((self.library/'uploaded.json').read_text())['cases'], self.report['cases'])
        response = self.client.post('/api/results/enrich?compact=1', json={'path':'uploaded.json'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('cases', response.json['report'])
        self.assertIn('cases', self.client.get('/api/results/file?path=uploaded.json').json['report'])

    def test_transient_build_failure_is_retried_without_a_source_change(self):
        with patch.object(ComparisonIndex, 'enrich_report', side_effect=OSError('temporarily locked')):
            result = self.client.get('/api/results/comparison').json
            self.assertIn('a.json', result['errors'])
        result = self.client.get('/api/results/comparison').json
        self.assertIn('a.json', result['reports'])
        self.assertEqual(result['errors'], {})

    def test_invalid_cache_is_rebuilt_and_path_boundary_is_preserved(self):
        self.client.get('/api/results/comparison')
        app.comparison_cache_path().write_text('broken', encoding='utf-8')
        self.assertIn('a.json', self.client.get('/api/results/comparison').json['reports'])
        for path in ('../outside.json', '/outside.json', 'missing.json'):
            self.assertEqual(self.client.get('/api/results/comparison', query_string={'path':path}).status_code, 404)
        cache = json.loads(app.comparison_cache_path().read_text())
        cache['revision'] = 'old-metric-code'
        app.comparison_cache_path().write_text(json.dumps(cache), encoding='utf-8')
        with patch.object(ComparisonIndex, 'enrich_report', wraps=enrich_report) as build:
            self.client.get('/api/results/comparison')
            build.assert_called_once()


if __name__ == '__main__':
    unittest.main()
