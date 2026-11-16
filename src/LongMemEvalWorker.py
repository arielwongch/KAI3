"""Independent LongMemEval worker with small browser status checkpoints."""
import argparse
import hashlib
from pathlib import Path
import time

from BenchmarkStore import Lease, atomic_json, path_for, read_json, write_snapshot
from BenchmarkWorker import DiskCancel
from LongMemEvalWeb import DATASETS


def view(report, run_id, config):
    effective = dict(report['manifest']['options'])
    effective['module'] = effective.pop('modules')[0]
    config = dict(config, condition=effective)
    cases = []
    for case in report['cases']:
        build = (case.get('builds') or [{}])[-1]
        cases.append(dict(question_id=case['question_id'], question_type=case['question_type'],
            status=case['status'], prediction=case.get('prediction'), judgment=case.get('judgment'),
            error=case.get('error') or case.get('judge_error'),
            ingested_messages=build.get('ingested_messages', 0)))
    return dict(id=run_id, status=report['status'], updated_at=time.time(), config=config,
                selected_question_ids=report['manifest']['selected_ids'],
                summary=report['summary'], cases=cases)


def run_worker(root, data_root, run_id):
    from LongMemEval import LongMemEvalRun, TYPES, validate_dataset
    from RequestPolicy import cancel_event, RequestCancelled
    root, data_root = Path(root), Path(data_root)
    lease = Lease(path_for(root, run_id, '.json.lease'))
    global_lease = None
    run = None
    token = None
    config = {}
    try:
        global_lease = Lease(root / 'web-worker.lease')
        config = read_json(path_for(root, run_id, '.web.json'))
        atomic_json(path_for(root, run_id, '.status.json'), dict(
            id=run_id, status='preparing', updated_at=time.time(), config=config))
        cancel = DiskCancel(path_for(root, run_id, '.cancel'))
        token = cancel_event.set(cancel)
        dataset_path = data_root / DATASETS[config['variant']]
        data = read_json(dataset_path)
        validate_dataset(data)
        ids = config['question_ids']
        if config['scope'] == 'smoke':
            # Freeze one question per available type, in the protocol's type order.
            ids = [next(c['question_id'] for c in data if c['question_type'] == kind)
                   for kind in TYPES if any(c['question_type'] == kind for c in data)]
        report_path = path_for(root, run_id)
        previous = read_json(report_path) if report_path.exists() else None
        with dataset_path.open('rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
        if config.get('selection_source_sha256') not in (None, digest):
            raise ValueError('Dataset file does not match the frozen baseline selection.')
        run = LongMemEvalRun(data, config['condition'], variant=config['variant'],
            dataset_revision=config['dataset_revision'], source_file_sha256=digest,
            repeat=config['repeat'], question_ids=ids, report=previous)

        def save(report):
            write_snapshot(report_path, report)
            atomic_json(path_for(root, run_id, '.status.json'), view(report, run_id, config))

        run.save = save
        run.persist()
        run.run(evaluate=config['evaluate'])
    except Exception as error:
        status = 'cancelled' if isinstance(error, RequestCancelled) else 'failed'
        value = view(run.report, run_id, config) if run else dict(id=run_id, config=config)
        value.update(status=status, error=str(error), updated_at=time.time())
        atomic_json(path_for(root, run_id, '.status.json'), value)
    finally:
        if token is not None:
            cancel_event.reset(token)
        if global_lease:
            global_lease.close()
        lease.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--store', required=True)
    parser.add_argument('--data', required=True)
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    run_worker(args.store, args.data, args.run_id)
