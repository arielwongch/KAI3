"""Offline protocol, isolation, audit, resume and comparison contracts."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from LongMemEval import (LongMemEvalRun, history_entries, validate_dataset, judge_prompt,
                        summarize, predictions, import_official_labels, compare, sha, validate_report)
import ExperimentRecording as R
from benchmark_helpers import FakeTokenizer


def dataset():
    return [dict(question_id='q1', question_type='knowledge-update', question='Where do I live?',
        question_date='2025-02-01', answer='Hong Kong', haystack_session_ids=['s1', 's2'],
        haystack_dates=['2024-01-01', '2025-01-01'], answer_session_ids=['s2'],
        haystack_sessions=[[dict(role='user', content='I live in London.'),
                            dict(role='assistant', content='I suggested a London route.')],
                           [dict(role='user', content='I moved to Hong Kong.', has_answer=True)]])]


class LongMemEvalTests(unittest.TestCase):
    def make(self, data=None, options=None, **kwargs):
        return LongMemEvalRun(data or dataset(), options or dict(module='sliding_window', max_stored_entries=10),
            variant='s_cleaned', dataset_revision='fixture-v1', source_file_sha256='fixture-hash',
            tokenizer=FakeTokenizer(), **kwargs)

    def answer(self, module, question, diagnostics, **kwargs):
        self.assertEqual(question, 'Where do I live?')
        self.assertEqual(kwargs['question_date'], '2025-02-01')
        diagnostics.update(supplied_context='context', context_artifact=R.capture('answer-context',
                           dict(supplied_context='context',
                                memory_state_artifact=diagnostics['memory_state_artifact'])), retrieved=[])
        return 'Hong Kong'

    def test_ingestion_allowlist_excludes_question_reference_and_labels(self):
        original = dataset()[0]
        modified = deepcopy(original)
        modified.update(question='SECRET', answer='SECRET', answer_session_ids=['s1'])
        modified['haystack_sessions'][1][0]['has_answer'] = False
        a, b = list(history_entries(original)), list(history_entries(modified))
        self.assertEqual(a, b)
        self.assertIn('2025-01-01', a[-1].text)
        self.assertIn('assistant:', a[1].text)
        self.assertNotIn('has_answer', json.dumps([vars(e) for e in a]))

    def test_validation_rejects_misalignment_duplicates_roles_and_unknown_evidence(self):
        for change in ('dates', 'ids', 'role', 'evidence', 'type', 'label'):
            data = dataset()
            c = data[0]
            if change == 'dates': c['haystack_dates'].pop()
            elif change == 'ids': c['haystack_session_ids'][1] = ''
            elif change == 'role': c['haystack_sessions'][0][0]['role'] = 'system'
            elif change == 'evidence': c['answer_session_ids'] = ['missing']
            elif change == 'type': c['question_type'] = 'locomo'
            else: c['haystack_sessions'][0][0]['has_answer'] = 'true'
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_dataset(data)
        with self.assertRaises(ValueError): validate_dataset(dataset() * 2)

    def test_official_numeric_answers_preserved_and_invalid_answers_rejected(self):
        for answer in (3, 1.5, 'Hong Kong'):
            data = dataset()
            data[0]['answer'] = answer
            original = deepcopy(data)
            validate_dataset(data)
            self.assertEqual(data, original)
            self.assertIn(json.dumps(answer), judge_prompt(data[0], 'answer'))
        for answer in (None, True, [], {}, float('nan'), float('inf')):
            data = dataset()
            data[0]['answer'] = answer
            with self.subTest(answer=answer), self.assertRaises(ValueError):
                validate_dataset(data)

    def test_repeated_sessions_and_empty_messages_preserve_occurrences(self):
        data = dataset()
        case = data[0]
        case['haystack_sessions'][0][0]['content'] = ''
        case['haystack_session_ids'].insert(1, case['haystack_session_ids'][0])
        case['haystack_dates'].insert(1, case['haystack_dates'][0])
        case['haystack_sessions'].insert(1, deepcopy(case['haystack_sessions'][0]))
        original = deepcopy(data)
        validate_dataset(data)
        entries = list(history_entries(case))
        self.assertEqual(data, original)
        self.assertEqual(len(entries), 5)
        self.assertEqual(len({e.metadata['dialogue_id'] for e in entries}), 5)
        self.assertEqual([e.metadata['session_index'] for e in entries], [0, 0, 1, 1, 2])
        self.assertEqual(entries[0].metadata['session'], entries[2].metadata['session'])
        self.assertTrue(entries[0].text.endswith('user: '))
        run = self.make(data=data)
        with patch('LongMemEval.direct_answer', side_effect=self.answer):
            report = run.run(evaluate=False)
        build = report['cases'][0]['builds'][0]
        self.assertEqual(build['ingested_messages'], 5)
        self.assertEqual([s['session_index'] for s in build['session_boundaries']], [0, 1])

    def test_run_records_state_prediction_and_separate_judgment(self):
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=self.answer), patch('LongMemEval.judge_answer',
                return_value=dict(correct=1, evaluator='fixture', model='fixture')):
            report = run.run()
        R.validate(report)
        result = report['cases'][0]
        self.assertEqual(result['status'], 'judged')
        self.assertEqual(result['builds'][0]['ingested_messages'], 3)
        frozen = R.get(report['recording'], result['memory_state_artifact'])
        self.assertEqual(len(frozen['fields']['buffer']['items']), 3)
        self.assertEqual(report['summary']['overall']['confirmed_success'], 1)
        self.assertIsNone(report['summary']['task_averaged_accuracy'])
        self.assertEqual(predictions(report), [dict(question_id='q1', hypothesis='Hong Kong')])

    def test_ingestion_failure_blocks_answer_and_stays_in_denominator(self):
        run = self.make()
        with patch('SlidingWindow.SlidingWindow.write', side_effect=ValueError('broken ingestion')), \
                patch('LongMemEval.direct_answer') as answer:
            report = run.run()
        answer.assert_not_called()
        self.assertEqual(report['cases'][0]['status'], 'ingestion_failed')
        self.assertEqual(report['summary']['overall']['confirmed_success'], 0)
        self.assertIsNone(report['summary']['overall']['judged_accuracy'])

    def test_judge_only_resume_reuses_paid_prediction_and_memory(self):
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=self.answer), \
                patch('LongMemEval.judge_answer', side_effect=ValueError('bad judgment')):
            report = run.run()
        resumed = self.make(report=report)
        with patch('LongMemEval.direct_answer') as answer, patch('LongMemEval.create_memory') as factory, \
                patch('LongMemEval.judge_answer', return_value=dict(correct=1, evaluator='fixture', model='fixture')):
            resumed.run()
        answer.assert_not_called()
        factory.assert_not_called()
        self.assertEqual(len(resumed.report['cases'][0]['builds']), 1)

    def test_resume_rejects_changed_data_controls_and_artifact(self):
        run = self.make()
        report = run.report
        with self.assertRaises(ValueError): self.make(report=report, options=dict(module='sliding_window', max_stored_entries=2))
        data = dataset(); data[0]['question_date'] = '2026-01-01'
        with self.assertRaises(ValueError): self.make(data=data, report=report)
        broken = deepcopy(report)
        broken['recording']['artifacts'].clear()
        with self.assertRaises(ValueError): self.make(report=broken)

    def test_official_import_matches_predictions_model_and_coverage(self):
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=self.answer):
            report = run.run(evaluate=False)
        rows = [dict(question_id='q1', hypothesis='Hong Kong',
                     autoeval_label=dict(model='gpt-4o-2024-08-06', label=True))]
        scored = import_official_labels(report, rows, 'gpt-4o-2024-08-06')
        self.assertEqual(scored['summary']['overall']['confirmed_success'], 1)
        self.assertNotIn('judgment', report['cases'][0])
        for bad in ([], rows * 2, [dict(rows[0], hypothesis='other')]):
            with self.assertRaises(ValueError): import_official_labels(report, bad, 'gpt-4o-2024-08-06')

    def test_judge_rubrics_and_abstention_are_distinct(self):
        case = dataset()[0]
        self.assertIn('updated answer', judge_prompt(case, 'x'))
        case['question_type'] = 'temporal-reasoning'
        self.assertIn('off-by-one', judge_prompt(case, 'x'))
        case['question_id'] = 'q_abs'
        self.assertIn('unanswerable', judge_prompt(case, 'x'))

    def test_accounting_keeps_failed_requests_and_unknown_usage(self):
        report = self.make().report
        c = report['cases'][0]
        c['builds'] = [dict(status='failed', provider_requests=[dict(phase='memory', tokens=None)]),
                       dict(status='completed', provider_requests=[dict(phase='memory', tokens=12)])]
        metrics = summarize(report)
        self.assertEqual(metrics['provider_usage']['memory']['known_tokens'], 12)
        self.assertIsNone(metrics['provider_usage']['memory']['tokens'])

    def test_pairing_and_budget_mismatch(self):
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=self.answer), patch('LongMemEval.judge_answer',
                return_value=dict(correct=0, evaluator='fixture', model='fixture')):
            left = run.run()
        right = deepcopy(left)
        right['run_id'] = 'independent-run'
        right['cases'][0]['builds'][0]['build_id'] = 'independent-build'
        right['cases'][0]['judgment']['correct'] = 1
        result = compare(left, right, resamples=20)
        self.assertEqual(result['delta_percentage_points'], 100)
        self.assertIsNone(result['confidence_interval_95'])
        right['manifest']['options']['memory_context_tokens'] = 50
        right['manifest_sha256'] = sha(right['manifest'])
        with self.assertRaises(ValueError): compare(left, right)

    def test_common_tokenizer_supplied_to_compaction_and_summary(self):
        from LongMemEval import create_memory, condition_options
        tokenizer = FakeTokenizer()
        compactor = create_memory(condition_options(dict(module='compaction')), tokenizer)
        summary = create_memory(condition_options(dict(module='summarization')), tokenizer)
        self.assertIs(compactor.tokenizer, tokenizer)
        self.assertIs(summary.tokenizer, tokenizer)

    def test_actual_reader_request_uses_date_roles_and_separate_answer_system(self):
        from test_memory_integration import FakeOpenAIClient
        run = self.make()
        fake = FakeOpenAIClient(['Hong Kong'])
        with patch('ProviderClient.client', fake):
            report = run.run(evaluate=False)
        request = fake.calls[0]
        self.assertEqual(request['reasoning_effort'], 'low')
        self.assertEqual(report['manifest']['reader_settings']['reasoning_effort'], 'low')
        text = str(request['messages'])
        self.assertIn('Question date: 2025-02-01', text)
        self.assertIn('assistant:', text)
        self.assertNotIn('has_answer', text)
        self.assertIn('Apply corrections', request['messages'][0]['content'])
        validate_report(report)
        self.assertEqual(report['summary']['provider_usage']['answer']['request_count'], 1)

    def test_all_deepseek_phases_use_low_and_memory_default_is_restored(self):
        from Diagnostics import memory_reasoning_effort
        from test_memory_integration import FakeOpenAIClient
        fake = FakeOpenAIClient(['short', 'Hong Kong', 'yes'])
        create = fake.chat.completions.create
        def complete(**kwargs):
            response = create(**kwargs)
            response.choices[0].finish_reason = 'stop'
            return response
        fake.chat.completions.create = complete
        outer = memory_reasoning_effort.set('high')
        try:
            run = self.make(options=dict(module='compaction', retain_percent=50))
            with patch('API.client', fake), patch('ProviderClient.client', fake):
                report = run.run()
            self.assertEqual(report['cases'][0]['status'], 'judged')
            self.assertEqual(len(fake.calls), 3)
            self.assertEqual([c['reasoning_effort'] for c in fake.calls], ['low'] * 3)
            self.assertEqual(fake.calls[-1]['extra_body']['thinking']['type'], 'disabled')
            self.assertEqual(report['manifest']['memory_reasoning_effort'], 'low')
            self.assertEqual(report['manifest']['judge_settings']['reasoning_effort'], 'low')
            build = report['cases'][0]['builds'][0]
            self.assertEqual(build['final_memory']['config']['model_settings']['reasoning_effort'], 'low')
            records = build['provider_requests'] + report['cases'][0]['diagnostics']['provider_requests']
            self.assertEqual({r['phase'] for r in records}, {'memory', 'answer', 'judge'})
            self.assertTrue(all(r['settings']['reasoning_effort'] == 'low' for r in records))
            self.assertEqual(memory_reasoning_effort.get(), 'high')
            with patch('API.client', fake):
                from API import call_api
                fake.response_text = 'outside run'
                call_api('system', 'input')
            self.assertEqual(fake.calls[-1]['reasoning_effort'], 'high')
            # Persistence failure must also unwind the run-scoped override.
            failed = self.make()
            failed.save = lambda report: (_ for _ in ()).throw(OSError('disk failure'))
            with self.assertRaises(Exception):
                failed.run()
            self.assertEqual(memory_reasoning_effort.get(), 'high')
        finally:
            memory_reasoning_effort.reset(outer)

    def test_prediction_tampering_rejected_even_when_archive_objects_are_valid(self):
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=self.answer):
            report = run.run(evaluate=False)
        report['cases'][0]['prediction'] = 'altered'
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            validate_report(report)

    def test_compaction_failure_is_a_formation_failure_not_a_wrong_answer(self):
        run = self.make(options=dict(module='compaction', retain_percent=50))
        with patch('Compaction.call_api', return_value=('x' * 10000, 0, 10)), \
                patch('LongMemEval.direct_answer') as answer:
            report = run.run()
        answer.assert_not_called()
        self.assertEqual(report['cases'][0]['status'], 'ingestion_failed')
        self.assertIsNone(report['summary']['overall']['judged_accuracy'])
        self.assertEqual(len(report['cases'][0]['builds'][0]['compaction_events']), 1)

    def test_checkpoint_error_stops_later_requests(self):
        from RequestPolicy import CheckpointError
        run = self.make()
        run.save = lambda report: (_ for _ in ()).throw(OSError('disk failed'))
        with patch('LongMemEval.direct_answer') as answer, self.assertRaises(CheckpointError):
            run.run()
        answer.assert_not_called()

    def test_answer_failure_reuses_frozen_formation_and_keeps_previous_attempt(self):
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=ValueError('answer unavailable')):
            report = run.run(evaluate=False)
        resumed = self.make(report=report)
        with patch('SlidingWindow.SlidingWindow.write') as write, \
                patch('LongMemEval.direct_answer', side_effect=self.answer):
            report = resumed.run(evaluate=False)
        write.assert_not_called()
        self.assertEqual(len(report['cases'][0]['builds']), 1)
        self.assertEqual(report['cases'][0]['status'], 'answered')
        self.assertNotIn('error', report['cases'][0])

    def test_all_existing_architectures_accept_common_tokenizer_controls(self):
        from MemoryConfig import MODULES
        from LongMemEval import create_memory, condition_options
        for mode in MODULES:
            with self.subTest(mode=mode):
                create_memory(condition_options(dict(module=mode)), FakeTokenizer())

    def test_sqlite_report_official_cli_roundtrip(self):
        from BenchmarkStore import read_json, write_snapshot
        root = Path(__file__).resolve().parents[1]
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=self.answer):
            report = run.run(evaluate=False)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            write_snapshot(path/'run.json', report)
            self.assertEqual(json.loads((path/'run.json').read_text())['recording']['layout'],
                             'sqlite-run-owned-sha256-v1')
            validate_report(read_json(path/'run.json'))
            command = [sys.executable, '-B', str(root/'tools/longmemeval.py')]
            result = subprocess.run(command + ['export', '--report', str(path/'run.json'),
                '--output', str(path/'predictions.jsonl')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            row = json.loads((path/'predictions.jsonl').read_text())
            row['autoeval_label'] = dict(model='gpt-4o-2024-08-06', label=True)
            (path/'labels.jsonl').write_text(json.dumps(row) + '\n')
            result = subprocess.run(command + ['import-labels', '--report', str(path/'run.json'),
                '--labels', str(path/'labels.jsonl'), '--evaluator-model', 'gpt-4o-2024-08-06',
                '--evaluator-revision', 'fixture-commit',
                '--output', str(path/'official.json')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            scored = read_json(path/'official.json')
            validate_report(scored)
            self.assertEqual(scored['summary']['overall']['confirmed_success'], 1)

    def test_shared_history_questions_remain_one_bootstrap_cluster(self):
        data = dataset()
        data.append(dict(deepcopy(data[0]), question_id='q2'))
        run = self.make(data=data)
        with patch('LongMemEval.direct_answer', side_effect=self.answer), patch('LongMemEval.judge_answer',
                return_value=dict(correct=1, evaluator='fixture', model='fixture')):
            report = run.run()
        other = deepcopy(report)
        other['run_id'] = 'independent-run'
        for index, case in enumerate(other['cases']):
            case['builds'][0]['build_id'] = 'independent-build-' + str(index)
        self.assertEqual(compare(report, other)['independent_history_clusters'], 1)

    def test_compaction_summary_deduplicates_and_separates_rollback_and_units(self):
        report = self.make(options=dict(module='compaction')).report
        tokenizer = dict(id='fixture')
        event = dict(event_id='e1', status='completed', committed=True,
            before_tokens=100, after_tokens=40, tokenizer=tokenizer,
            attempts=[dict(validation_error='over_budget'), dict(status='accepted')])
        rolled_back = dict(deepcopy(event), event_id='e2', committed=False)
        failed = dict(event_id='e3', status='failed', committed=False, stop_reason='insufficient_progress',
            attempts=[dict(validation_error='incomplete_response')])
        other_units = dict(deepcopy(event), event_id='e4', tokenizer=dict(id='other'),
                           before_tokens=20, after_tokens=10, attempts=[dict(status='accepted')])
        report['cases'][0]['builds'] = [
            dict(build_id='failed-build', status='failed', compaction_events=[failed, rolled_back]),
            dict(build_id='complete-build', status='completed', compaction_events=[event, other_units],
                 final_memory=dict(config=dict(active_tokens=50, depth=2, tokenizer=tokenizer),
                                   compaction_events=[deepcopy(event), deepcopy(other_units)]))]
        original = deepcopy(report)
        metrics = summarize(report)['compaction']
        self.assertEqual(report, original)
        self.assertEqual(metrics['event_count'], 4)
        self.assertEqual(metrics['generation_attempt_count'], 6)
        self.assertEqual(metrics['stop_reason_counts']['insufficient_progress'], 1)
        self.assertEqual(metrics['retry_operation_count'], 3)
        self.assertEqual(metrics['recovered_operation_count'], 2)
        self.assertEqual(metrics['recovered_committed_operation_count'], 1)
        self.assertEqual(metrics['rejection_counts'], dict(over_budget=2, incomplete_response=1))
        self.assertEqual([g['retained_percent'] for g in metrics['event_retention_by_tokenizer']], [[40], [50]])
        self.assertEqual(metrics['completed_builds'][0]['active_tokens'], 50)
        self.assertIsNone(metrics['final_footprint_ratio'])
        self.assertIsNone(summarize(self.make().report)['compaction'])

    def test_compaction_summary_flags_conflicting_and_missing_event_ids(self):
        report = self.make(options=dict(module='compaction')).report
        report['cases'][0]['builds'] = [dict(build_id='b', status='failed',
            compaction_events=[dict(event_id='e', status='failed'), dict(status='failed')],
            final_memory=dict(compaction_events=[dict(event_id='e', status='completed')]))]
        metrics = summarize(report)['compaction']
        self.assertEqual(metrics['event_count'], 0)
        self.assertEqual(metrics['conflicting_event_count'], 1)
        self.assertEqual(metrics['missing_event_identity_count'], 1)
        self.assertIsNone(metrics['retry_recovery_rate'])

    def test_comparison_rejects_self_unfinished_and_reused_constructions(self):
        run = self.make()
        with patch('LongMemEval.direct_answer', side_effect=self.answer), patch('LongMemEval.judge_answer',
                return_value=dict(correct=1, evaluator='fixture', model='fixture')):
            left = run.run()
        with self.assertRaisesRegex(ValueError, 'distinct run'):
            compare(left, left)
        right = deepcopy(left)
        right['run_id'] = 'independent-run'
        with self.assertRaisesRegex(ValueError, 'reuse memory'):
            compare(left, right)
        right['cases'][0]['builds'][0]['build_id'] = 'independent-build'
        for status in ('prepared', 'running', 'cancelled', 'interrupted'):
            right['status'] = status
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, 'completed runs'):
                compare(left, right)
        right['status'] = 'completed'
        right['cases'][0].pop('judgment')
        right['cases'][0]['status'] = 'answered'
        with self.assertRaisesRegex(ValueError, 'judgments'):
            compare(left, right)
        # A settled operational failure stays in the selected denominator.
        right['cases'][0].pop('prediction')
        right['cases'][0]['status'] = 'answer_failed'
        self.assertEqual(compare(left, right)['delta_percentage_points'], -100)
        right['cases'][0]['status'] = 'pending'
        with self.assertRaisesRegex(ValueError, 'unfinished cases'):
            compare(left, right)

    def test_cli_help_and_prepare_make_no_calls(self):
        root = Path(__file__).resolve().parents[1]
        help_result = subprocess.run([sys.executable, '-B', str(root/'tools/longmemeval.py'), '--help'],
                                    capture_output=True, text=True)
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/'data.json').write_text(json.dumps(dataset()), encoding='utf-8')
            (path/'condition.json').write_text(json.dumps(dict(module='sliding_window')), encoding='utf-8')
            command = [sys.executable, '-B', str(root/'tools/longmemeval.py'), 'run',
                '--dataset', str(path/'data.json'), '--condition', str(path/'condition.json'),
                '--variant', 's_cleaned', '--dataset-revision', 'fixture', '--output', str(path/'run.json')]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('No provider calls', result.stdout)
            self.assertEqual(json.loads((path/'run.json').read_text())['status'], 'prepared')
            repeat = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(repeat.returncode, 0)


if __name__ == '__main__':
    unittest.main()
