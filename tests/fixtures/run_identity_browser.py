"""Real routes with disposable reports and no benchmark/provider execution."""
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
os.environ.setdefault('DEEPSEEK_API_KEY', 'test-only')
import app
import ExperimentRecording as Recording
from Benchmark import BenchmarkJob
from flask import jsonify
from werkzeug.serving import make_server

temporary = tempfile.TemporaryDirectory()
app.RUN_STORE = Path(temporary.name)/'runs'
app.RESULT_LIBRARY = Path(temporary.name)/'results'
app.COMPARISON_CACHE_DIR = Path(temporary.name)/'comparison'
app.RUN_STORE.mkdir()
app.RESULT_LIBRARY.mkdir()
data = [dict(sample_id='fixture', conversation={'session_1': [
    dict(speaker='Alice', text='I live in Rome.', dia_id='D1:1')]},
    qa=[dict(question='Where does Alice live?', answer='Rome', category=4)])]
for number in (1, 2):
    job = BenchmarkJob(data, dict(module='full_context'))
    job.result.update(run_id=f'fixture-run-{number}', status='completed', updated_at=100+number,
        progress=dict(completed=1, total=1, percent=100),
        cases=[dict(module='full_context', sample_id='fixture', question_index=0, category=4,
            question='Where does Alice live?', answer='Rome', prediction='Rome', correct=1,
            diagnostics=dict(memory_context_tokens=6, answer_tokens=10, answer_seconds=1,
                             retrieval_seconds=0, status='completed'))])
    archive = job.result['recording']
    state = Recording.put(archive, 'memory-state', {})
    context = Recording.put(archive, 'answer-context', dict(memory_state_artifact=state, supplied_context='Alice lives in Rome.'))
    case = job.result['cases'][0]
    case['diagnostics'].update(memory_state_artifact=state, context_artifact=context, supplied_context='Alice lives in Rome.')
    case['prediction_artifact'] = Recording.put(archive, 'prediction', dict(text='Rome', context_artifact=context, memory_state_artifact=state))
    report = job.snapshot()
    (app.RESULT_LIBRARY/f'result-{number}.json').write_text(json.dumps(report), encoding='utf-8')
    app.jobs[job.result['run_id']] = job

app.app.view_functions['default_benchmark_dataset'] = lambda: jsonify(dataset=data, filename='synthetic.json')
starts = []


def fake_start(job):
    starts.append(job.result['run_id'])
    job.result.update(status='completed', scores=[], efficiency=[])


app.start_benchmark = fake_start


@app.app.get('/fixture-state')
def fixture_state():
    return jsonify(starts=starts)


@app.app.before_request
def offline_longmemeval():
    from flask import request
    if request.path == '/api/longmemeval/datasets':
        return jsonify(revision='fixture', datasets=[dict(variant='s_cleaned', available=True,
            bytes=1000, filename='fixture-longmemeval.json')])
    if request.path == '/api/longmemeval/runs' and request.method == 'GET':
        return jsonify(runs=[])


@app.app.after_request
def offline_assets(response):
    if response.mimetype == 'text/html':
        html = response.get_data(as_text=True)
        html = html.replace('<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>',
            '<script>window.marked={parse:s=>s};window.DOMPurify={sanitize:s=>s};</script>')
        response.set_data(html.replace('<script src="https://cdn.jsdelivr.net/npm/dompurify@3.1.6/dist/purify.min.js"></script>', ''))
    return response


if __name__ == '__main__':
    server = make_server('127.0.0.1', 0, app.app)
    print(f'PREVIEW_PORT={server.server_port}', flush=True)
    server.serve_forever()
