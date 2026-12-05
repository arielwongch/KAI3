import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'compaction_prompts'))
import compaction_prompt_study as study
from compaction_prompt_trial import candidate_prompt, ADDITIONS, recent_changes_prompt


class Tokenizer:
    identity = {'id': 'test-characters'}

    def count(self, text):
        return len(text)


class StudyTests(unittest.TestCase):
    def test_production_matches_selected_candidate(self):
        from Compaction import recent_changes_prompt as production_prompt
        for target, goal in ((5000, 4500), (5000, 1100), (3, 1)):
            self.assertEqual(production_prompt(target, goal),
                             candidate_prompt('recent_b', '', goal, target))

    def test_hybrid_keeps_control_and_repair_budget(self):
        for goal in (900, 225):
            control, actual = recent_changes_prompt(1000, goal)
            text, returned = candidate_prompt('recent_ab', '', goal, 1000)
            self.assertEqual(returned, actual)
            self.assertEqual(text.splitlines()[-2:], [ADDITIONS['a'], ADDITIONS['b']])
            self.assertTrue(text.startswith(control + '\n'))

    @patch('API.call_api', return_value=('note', 0, 1))
    def test_capture_and_matched_replay(self, provider):
        entries = [study.MemoryEntry('x' * 50, {}) for _ in range(26)]
        result = study.run_condition(entries, Tokenizer(), study.CONTROL, 75, 100,
                                     capture_cycles=study.CYCLES)
        self.assertEqual([f['cycle'] for f in result['frozen']], list(study.CYCLES))
        frame = result['frozen'][-1]
        provider.reset_mock()
        replay = study.run_condition([study.MemoryEntry(frame['source'], {})], Tokenizer(),
                                     'recent_a', 75, 100, replay=True)
        self.assertEqual(provider.call_args.args[1], 'ORIGINAL CONVERSATION:\n' + frame['source'])
        self.assertEqual(replay['events'][0]['target_tokens'], frame['target'])
        self.assertEqual(study.metrics(replay)['strict_first'], 1)
        full = study.run_condition(entries, Tokenizer(), 'recent_ab', 50, 100, checkpoints=True)
        self.assertEqual(set(full['snapshots']), {'middle', 'final'})

    def test_blind_scoring_resume_and_rank(self):
        facts = next(iter(study.CASES['dev'].values()))
        def ask(prompt, payload):
            self.assertEqual(set(json.loads(payload)), {'memory', 'questions'})
            return json.dumps(['roster', 'Mira', 'Linden', '2032-05-18', 'badges', 'unknown']), 0, 1
        scores = study.score('frozen', facts, ask)
        self.assertTrue(all(item['correct'] for item in scores.values()))
        jobs = [['case', v, 75] for v in (study.CONTROL, 'recent_a')]
        def perform(*key):
            return dict(status='passed', scores={'middle':scores, 'final':scores},
                        metrics=dict(events=2, strict_final=2, retries=0))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report'
            study.execute_schedule(path, False, {'jobs':jobs}, jobs, perform)
            study.execute_schedule(path, True, {'jobs':jobs}, jobs, lambda *key: self.fail('repeated'))
            rows = study.read_report(path)[1:]
        self.assertEqual(study.ranking(rows, jobs)['selected'], study.CONTROL)
        rows[0]['scores']['final']['commitment']['correct'] = False
        self.assertEqual(study.ranking(rows, jobs)['selected'], 'recent_a')
        rows[1]['metrics']['strict_final'] = 1
        self.assertEqual(study.ranking(rows, jobs)['selected'], study.CONTROL)

    @patch('LongMemEval.judge_answer', return_value={'correct': 1})
    def test_score_then_rank_commands(self, judge):
        from contextlib import redirect_stdout
        from io import StringIO
        case_id = next(iter(study.CASES['dev']))
        jobs = [[case_id, study.CONTROL, p] for p in study.PERCENTAGES]
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / 'history.jsonl'
            scores = Path(directory) / 'scores.jsonl'
            plan = dict(stage='history', split='dev', jobs=jobs, example_prompts={study.CONTROL:'frozen prompt'})
            def condition(*key):
                return dict(status='passed', snapshots={'middle':'notes', 'final':'notes'},
                            benchmark=dict(question='Which item?', question_date='today'),
                            metrics=dict(events=2, strict_final=2, retries=0))
            study.execute_schedule(history, False, plan, jobs, condition)
            answers = ['roster', 'Mira', 'Linden', '2032-05-18', 'badges', 'unknown']
            def ask(system, payload):
                return (json.dumps(answers) if 'questions' in json.loads(payload) else 'roster', 0, 1)
            with patch('API.call_api', side_effect=ask), patch.object(sys, 'argv', [
                    'study', 'score', '--input', str(history), '--output', str(scores), '--execute']):
                study.main()
            with patch.object(sys, 'argv', ['study', 'rank', '--input', str(scores)]), redirect_stdout(StringIO()) as out:
                study.main()
            result = json.loads(out.getvalue())
            self.assertEqual(result['example_system_prompt'], 'frozen prompt')
            self.assertEqual(result['variants'][study.CONTROL]['correct'], 33)
            self.assertEqual(judge.call_count, 3)
