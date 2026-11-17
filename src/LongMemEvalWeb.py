"""Local web controls for isolated, detached LongMemEval runs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, render_template, request, Response, stream_with_context
from BenchmarkStore import Lease, atomic_json, lease_held, path_for, read_json

web = Blueprint('longmemeval', __name__)
DATASETS = {
    's_cleaned': 'longmemeval_s_cleaned.json',
    'm_cleaned': 'longmemeval_m_cleaned.json',
    'oracle': 'longmemeval_oracle.json',
}
DEFAULT_REVISION = '98d7416c24c778c2fee6e6f3006e7a073259d48f'
ACTIVE = {'starting', 'preparing', 'prepared', 'running', 'cancelling'}


def baseline_selection(size=100):
    from LongMemEval import sha
    folder = Path(__file__).resolve().parents[1] / 'data' / 'longmemeval'
    prefix = 'pilot5' if size == 5 else f'baseline{size}'
    manifest = json.loads((folder / (prefix + '-manifest.json')).read_text(encoding='utf-8'))
    ids = json.loads((folder / (prefix + '-ids.json')).read_text(encoding='utf-8'))
    if (not isinstance(ids, list) or len(ids) != size
            or any(not isinstance(i, str) or not i for i in ids)
            or len(set(ids)) != size or ids != manifest.get('selected_ids')
            or sha(ids) != manifest.get('selected_ids_sha256')):
        raise ValueError('The fixed baseline selection is invalid.')
    return manifest


def roots():
    project = Path(__file__).resolve().parents[1]
    return (Path(current_app.config.get('LONGMEMEVAL_DATA', project / 'data' / 'longmemeval')),
            Path(current_app.config.get('LONGMEMEVAL_STORE', project / 'instance' / 'longmemeval')))


def state(root, run_id):
    try:
        value = read_json(path_for(root, run_id, '.status.json'))
    except FileNotFoundError:
        value = dict(id=run_id, status='failed', updated_at=0,
                     config=read_json(path_for(root, run_id, '.web.json')),
                     error='The status checkpoint is missing. Resume or delete this saved run.')
    if 'cases' not in value and path_for(root, run_id).is_file():
        # A failed resume can occur before constructing the runner. Keep prior
        # answers and effective settings visible without loading large artifacts.
        from LongMemEvalWorker import view
        recovered = view(report_index(root, run_id), run_id, value.get('config', {}))
        value = dict(recovered, **{k: v for k, v in value.items() if k != 'config'})
    held = lease_held(path_for(root, run_id, '.json.lease'))
    starting = value['status'] == 'starting' and time.time() - value.get('updated_at', 0) < 30
    value['active'] = held or starting
    if value['status'] in ACTIVE and not value['active']:
        value.update(status='interrupted', error='The worker stopped. Resume to continue from saved checkpoints.')
    cases = value.get('cases', [])
    evaluate = value.get('config', {}).get('evaluate', True)
    terminal = {'judged', 'judge_failed', 'answer_failed', 'ingestion_failed', 'context_limit_exceeded'}
    if not evaluate:
        terminal.add('answered')
    completed = sum(case['status'] in terminal for case in cases)
    value['progress'] = dict(completed=completed, total=len(cases),
                             percent=100 * completed / len(cases) if cases else 0)
    unfinished = any(case.get('prediction') is None or
                     (evaluate and not case.get('judgment')) for case in cases)
    value['resumable'] = not value['active'] and (unfinished or (not cases and value['status'] != 'completed'))
    value['deletable'] = not value['active'] and not lease_held(path_for(root, run_id, '.export.lease'))
    value['exportable'] = path_for(root, run_id).is_file()
    return value


def launch(root, run_id, data_root):
    """Use the server's interpreter and a hidden independent process."""
    args = [sys.executable, str(Path(__file__).with_name('LongMemEvalWorker.py')),
            '--store', str(root.resolve()), '--data', str(data_root.resolve()), '--run-id', run_id]
    options = dict(stdin=subprocess.DEVNULL, close_fds=True,
                   cwd=str(Path(__file__).resolve().parents[1]))
    if os.name == 'nt':
        options['creationflags'] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        options['startupinfo'] = startup
    else:
        options['start_new_session'] = True
    with path_for(root, run_id, '.log').open('ab') as log:
        return subprocess.Popen(args, stdout=log, stderr=log, **options)


def assert_idle(root):
    if lease_held(root / 'web-worker.lease'):
        raise ValueError('A LongMemEval run is active. Stop it or wait for completion.')
    for path in root.glob('*.web.json'):
        run_id = path.name[:-len('.web.json')]
        if state(root, run_id)['active']:
            raise ValueError('A LongMemEval run is active. Stop it or wait for completion.')


def start(root, run_id, data_root, previous=None):
    value = dict(previous or {}, id=run_id, status='starting', updated_at=time.time(), active=True)
    value.pop('error', None)
    path_for(root, run_id, '.cancel').unlink(missing_ok=True)
    atomic_json(path_for(root, run_id, '.status.json'), value)
    try:
        launch(root, run_id, data_root)
    except Exception as error:
        value.update(status='failed', active=False, error=str(error))
        atomic_json(path_for(root, run_id, '.status.json'), value)
        raise
    return value


@web.errorhandler(ValueError)
def invalid(error):
    return jsonify(error=str(error)), 400


@web.errorhandler(OSError)
def unavailable(error):
    return jsonify(error='Local run files are unavailable: ' + str(error)), 503


@web.get('/longmemeval')
def page():
    return render_template('longmemeval.html')


@web.get('/api/longmemeval/datasets')
def datasets():
    data_root, _ = roots()
    return jsonify(revision=DEFAULT_REVISION, datasets=[
        dict(variant=variant, filename=name, available=(data_root / name).is_file(),
             bytes=(data_root / name).stat().st_size if (data_root / name).is_file() else None)
        for variant, name in DATASETS.items()])


@web.get('/api/longmemeval/runs')
def runs():
    _, root = roots()
    values = []
    for path in root.glob('*.web.json'):
        try:
            value = state(root, path.name[:-len('.web.json')])
            value.pop('cases', None)
            values.append(value)
        except (OSError, ValueError):
            current_app.logger.warning('Cannot read LongMemEval run %s', path.name)
    return jsonify(runs=sorted(values, key=lambda v: v.get('updated_at', 0), reverse=True))


@web.post('/api/longmemeval/runs')
def create():
    from LongMemEval import condition_options
    payload = request.get_json()
    if not isinstance(payload, dict):
        raise ValueError('Expected run settings.')
    variant = payload.get('variant', 's_cleaned')
    if not isinstance(variant, str) or variant not in DATASETS:
        raise ValueError('Choose S, M, or Oracle.')
    data_root, root = roots()
    if not (data_root / DATASETS[variant]).is_file():
        raise ValueError('Place the selected dataset in data/longmemeval first.')
    revision = payload.get('dataset_revision', '')
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError('Enter the dataset revision.')
    scope = payload.get('scope', 'all')
    if scope not in ('smoke', 'all', 'custom', 'baseline100', 'baseline50', 'pilot5'):
        raise ValueError('Choose a valid question selection.')
    ids = payload.get('question_ids')
    baseline = None
    if scope in ('baseline100', 'baseline50', 'pilot5'):
        baseline = baseline_selection({'baseline100': 100, 'baseline50': 50, 'pilot5': 5}[scope])
        if variant != baseline['variant'] or revision.strip() != baseline['dataset_revision']:
            raise ValueError('The fixed baseline requires the pinned S dataset revision.')
        ids = baseline['selected_ids']
    if scope == 'custom' and (not isinstance(ids, list) or not ids or
            any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids)):
        raise ValueError('Custom selection requires unique question IDs.')
    repeat = payload.get('repeat', 1)
    if type(repeat) is not int or repeat < 1:
        raise ValueError('Repeat must be a positive integer.')
    evaluate = payload.get('evaluate', True)
    if type(evaluate) is not bool:
        raise ValueError('Judge selection must be boolean.')
    condition = payload.get('condition', {'module': 'compaction'})
    if not isinstance(condition, dict) or not isinstance(condition.get('module'), str):
        raise ValueError('Choose a memory architecture.')
    normalized = condition_options(condition)
    condition = dict(normalized)
    condition['module'] = condition.pop('modules')[0]
    config = dict(variant=variant, dataset_revision=revision.strip(), scope=scope,
                  question_ids=ids if scope in ('custom', 'baseline100', 'baseline50', 'pilot5') else None, repeat=repeat,
                  evaluate=evaluate, condition=condition)
    if baseline is not None:
        config['selection_source_sha256'] = baseline['source_file_sha256']
    root.mkdir(parents=True, exist_ok=True)
    with_lease = Lease(root / 'web-launch.lease')
    try:
        assert_idle(root)
        run_id = str(uuid4())
        atomic_json(path_for(root, run_id, '.web.json'), config)
        value = start(root, run_id, data_root, dict(config=config))
    finally:
        with_lease.close()
    return jsonify(value), 202


@web.get('/api/longmemeval/runs/<run_id>')
def status(run_id):
    _, root = roots()
    if not path_for(root, run_id, '.web.json').is_file():
        return jsonify(error='Run not found.'), 404
    return jsonify(state(root, run_id))


@web.post('/api/longmemeval/runs/<run_id>/resume')
def resume(run_id):
    data_root, root = roots()
    if not path_for(root, run_id, '.web.json').is_file():
        return jsonify(error='Run not found.'), 404
    lock = Lease(root / 'web-launch.lease')
    try:
        assert_idle(root)
        previous = state(root, run_id)
        if not previous['resumable']:
            return jsonify(error='This run has no unfinished work.'), 409
        value = start(root, run_id, data_root, previous)
    finally:
        lock.close()
    return jsonify(value), 202


def regular_run_file(root, path):
    """Validate each exact target before reading/exporting or deleting run files."""
    if path.parent.resolve() != root.resolve() or path.is_symlink() or path.resolve().parent != root.resolve():
        raise ValueError('Run files must stay inside the run store.')
    if path.exists() and not path.is_file():
        raise OSError('Run files must be regular files.')


def report_index(root, run_id):
    path = path_for(root, run_id)
    regular_run_file(root, path)
    with path.open(encoding='utf-8-sig') as source:
        report = json.load(source)
    if not isinstance(report, dict) or report.get('schema') != 'kai3-longmemeval-v1':
        raise ValueError('Expected a LongMemEval report.')
    path_for(root, report.get('run_id'))  # Validate the run-owned artifact basename.
    return report


@web.get('/api/longmemeval/runs/<run_id>/export')
def export_report(run_id):
    _, root = roots()
    if not path_for(root, run_id, '.web.json').is_file():
        return jsonify(error='Run not found.'), 404
    lock = Lease(root / 'web-launch.lease')
    export_lease = None
    try:
        index = report_index(root, run_id)
        regular_run_file(root, path_for(root, index['run_id'], '.artifacts.sqlite3'))
        regular_run_file(root, path_for(root, run_id, '.export.lease'))
        export_lease = Lease(path_for(root, run_id, '.export.lease'))
        report = read_json(path_for(root, run_id))
    except BaseException:
        if export_lease:
            export_lease.close()
        raise
    finally:
        lock.close()

    def chunks():
        try:
            # Artifacts.items() lazily materializes payloads into a portable JSON.
            buffer, size = [], 0
            for chunk in json.JSONEncoder(ensure_ascii=False, allow_nan=False,
                                          separators=(',', ':')).iterencode(report):
                buffer.append(chunk)
                size += len(chunk)
                if size >= 65536:
                    yield ''.join(buffer)
                    buffer, size = [], 0
            if buffer:
                yield ''.join(buffer)
        finally:
            export_lease.close()

    response = Response(stream_with_context(chunks()), mimetype='application/json',
                        headers={'Content-Disposition': f'attachment; filename="{run_id}.json"',
                                 'Cache-Control': 'no-store'})
    response.call_on_close(export_lease.close)
    return response


@web.delete('/api/longmemeval/runs/<run_id>')
def delete(run_id):
    _, root = roots()
    config_path = path_for(root, run_id, '.web.json')
    if not config_path.is_file():
        return jsonify(error='Run not found.'), 404
    lock = Lease(root / 'web-launch.lease')
    worker_lease = None
    try:
        if not state(root, run_id)['deletable']:
            return jsonify(error='Cancel the run and wait until it stops or finishes exporting before deleting it.'), 409
        worker_path = path_for(root, run_id, '.json.lease')
        regular_run_file(root, worker_path)
        worker_lease = Lease(worker_path)
        # No globs for deletion: remove only this run's known files.
        paths = [path_for(root, run_id, suffix) for suffix in
                 ('.log', '.cancel', '.export.lease')]
        report_path = path_for(root, run_id)
        if report_path.exists():
            report = report_index(root, run_id)
            artifact_id = report['run_id']
            # Older web runs use a separate internal UUID. Never remove an archive
            # that another saved report references, including imported copies.
            for candidate in root.glob('*.json'):
                if candidate == report_path or candidate.name.endswith(('.web.json', '.status.json')):
                    continue
                regular_run_file(root, candidate)
                try:
                    with candidate.open(encoding='utf-8-sig') as source:
                        other = json.load(source)
                except json.JSONDecodeError:
                    continue
                if (isinstance(other, dict) and other.get('run_id') == artifact_id
                        and isinstance(other.get('recording'), dict)
                        and other['recording'].get('layout') == 'sqlite-run-owned-sha256-v1'):
                    raise ValueError('Another report shares this artifact store. Keep its files together.')
            paths += [path_for(root, artifact_id, suffix) for suffix in
                      ('.artifacts.sqlite3-journal', '.artifacts.sqlite3-wal',
                       '.artifacts.sqlite3-shm', '.artifacts.sqlite3')]
        paths += [report_path, path_for(root, run_id, '.status.json'), config_path]
        for path in paths:
            regular_run_file(root, path)
        # Checkpoints and configuration stay listed if an earlier removal fails.
        for path in paths:
            path.unlink(missing_ok=True)
    except OSError:
        return jsonify(error='Could not remove all run files. The run remains listed; retry deletion.'), 503
    finally:
        if worker_lease:
            worker_lease.close()
        lock.close()
    worker_path.unlink(missing_ok=True)
    return jsonify(deleted=run_id)


@web.post('/api/longmemeval/runs/<run_id>/cancel')
def cancel(run_id):
    _, root = roots()
    if not path_for(root, run_id, '.web.json').is_file():
        return jsonify(error='Run not found.'), 404
    value = state(root, run_id)
    if value['active']:
        path_for(root, run_id, '.cancel').touch()
    return jsonify(message='Stop requested. The current request may finish before the run stops.')


@web.get('/api/longmemeval/runs/<run_id>/predictions')
def export(run_id):
    _, root = roots()
    if not path_for(root, run_id, '.web.json').is_file():
        return jsonify(error='Run not found.'), 404
    value = state(root, run_id)
    rows = [dict(question_id=c['question_id'], hypothesis=c['prediction'])
            for c in value.get('cases', []) if c.get('prediction') is not None]
    if not rows:
        raise ValueError('No answers have been saved yet.')
    return Response(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows),
                    mimetype='application/x-ndjson',
                    headers={'Content-Disposition': f'attachment; filename="{run_id}.predictions.jsonl"'})
