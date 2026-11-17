"""One-time, audited v5-to-v6 recovery for the requested failed compaction run.

Default is validation only. --apply backs up and migrates the stopped checkpoint;
it never starts a worker or makes provider calls. Normal resume checks stay strict.
"""
import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

RUN_ID = '50b659b0-bb2b-40ce-a6ed-8b2fd052f9d0'
OLD_PROMPT = '5607ced6a44aa10148698da5bc5c9f0929cea118692bed6d2d8ec1946b6f56c6'
# Exact source pairs reviewed for this run. Any additional execution change fails.
SOURCE_CHANGES = {
    'src/Benchmark.py': ('d5881e12f84d008f3bec196f2571337da81c3e5a2406424b0073f82b6eda6180',
                         'd20f78b08641c5cc5d81d1da9f4ead9ccb7152fad9e1a98bd68f3caa83922100'),
    'src/BenchmarkWorker.py': ('38f396edde8747e7f447cc9b9cc283c97ee860bf2b14cdd4743f6a1374426352',
                               'd8247b099c5ac9e3429309d5c9526f7a1d10cba1e955d05e959da3e69ac6b51c'),
    'src/CampaignAnalysis.py': ('526bc56a6da4cc550356aa850bd7d1e2131e2db9c54ab783f32aa69533d9c370',
                                '6f00d183fe9849e3e618e3c2e6fcb10fb5d468506fce826699a5629a12d7abbb'),
    'src/Compaction.py': ('0fbee40ef6b08f09b63c713046ef6caba328f0aef8c4bc80c24f9a1150237c0c',
                          'b6ea751fb8764fe5f01c432ef3f7c61f2946f1553b9e2514c94814f4de199ebc'),
    'src/CompactionAnalysis.py': ('c1f7e6d7801823ea5ac1e1206b89dc2536325dfe253e448c787302ff1d9a9a2c',
                                  'ff65bf8a29e61dd18b2203ffd9e4ccf2a011bf23d36c1130349338466edcc96d'),
    'src/ExperimentRecording.py': ('9c831a8aeaefd72406ca3105963dc315d5e1f630fa3924665b49f4b57b1fc14c',
                                   'b0f64525dd4b3af4a37721653575264c606f23d3f1c121157d44ec991a0a1ca4'),
}


def prepare_recovery(previous, data):
    from AuditProvenance import code_identity, digest
    from Benchmark import BenchmarkJob
    from Compaction import COMPACTION_PROMPT, COMPACTION_RETRY_POLICY
    from ExperimentRecording import validate, sha256

    validate(previous)
    if (previous.get('run_id') != RUN_ID or previous.get('config', {}).get('modules') != ['compaction']
            or previous.get('status') not in ('completed', 'failed', 'cancelled', 'interrupted')
            or previous.get('memory_prompt_hash') != OLD_PROMPT or previous.get('policy_migrations')):
        raise ValueError('Recovery requires the authorized stopped run with its original v5 prompt.')
    old = previous.get('code_identity') or {}
    files = old.get('source_files')
    if not isinstance(files, dict) or old.get('source_sha256') != digest(files):
        raise ValueError('Invalid original code identity.')
    current = code_identity()
    expected = dict(files)
    for name, (before, after) in SOURCE_CHANGES.items():
        if files.get(name) != before or current['source_files'].get(name) != after:
            raise ValueError('Unaudited recovery source: ' + name)
        expected[name] = after
    tool = 'tools/recover_compaction_policy.py'
    if tool in files:
        raise ValueError('Recovery tool was already part of the original condition.')
    expected[tool] = current['source_files'][tool]
    if expected != current['source_files']:
        raise ValueError('Additional execution changes prevent this recovery.')
    cases = previous.get('cases', [])
    if any(c.get('prediction') is not None and c.get('correct') is None for c in cases):
        raise ValueError('This recovery only supports completed answers and unanswered formation failures.')
    pending = {str(c['sample_id']) for c in cases if c.get('correct') is None}
    if not pending or any(c.get('case_state') != 'ingestion_blocked' for c in cases if c.get('correct') is None):
        raise ValueError('Recovery requires unanswered ingestion-blocked cases.')
    migrated = deepcopy(previous)
    migrated['code_identity'] = current
    migrated['memory_prompt_hash'] = digest(COMPACTION_PROMPT)
    migrated['policy_migrations'] = [dict(
        version=1, kind='authorized-compaction-formation-recovery', applied_at=time.time(),
        original_report_sha256=sha256(previous), from_code_identity=deepcopy(old),
        to_code_identity=deepcopy(current), from_memory_prompt_hash=OLD_PROMPT,
        to_memory_prompt_hash=migrated['memory_prompt_hash'], retry_policy=COMPACTION_RETRY_POLICY,
        pending_sample_ids=sorted(pending), retained_cases_sha256=sha256(cases),
        semantics='Original outputs and costs are unchanged. Only failed formations use the new policy. Not a fixed-policy experiment.')]
    migrated['updated_at'] = time.time()
    # Validate every normal resume guard, including data, predictions and frozen
    # identities, before writing anything. No execution or provider call occurs.
    job = BenchmarkJob.resume(data, migrated)
    if pending & job._frozen_cache.keys():
        raise ValueError('Pending samples have reusable memory; this recovery must rebuild only failed formations.')
    if job.result['cases'] != cases:
        raise ValueError('Recovery changed saved answers.')
    return migrated, dict(run_id=RUN_ID, resumable=True, saved_answers=sum(c.get('correct') is not None for c in cases),
                          pending_questions=sum(c.get('correct') is None for c in cases),
                          rebuild_samples=sorted(pending), frozen_memories=len(job._frozen_cache))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store', default='instance/benchmark_runs')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    from BenchmarkStore import Lease, path_for, read_json, write_snapshot
    from BenchmarkHistory import cache_summary
    root = Path(args.store).resolve()
    path = path_for(root, RUN_ID)
    with ExitStack() as stack:
        for lease_path in (path_for(root, 'worker-global', '.lease'), path_for(root, RUN_ID, '.lease')):
            lease = Lease(lease_path)
            stack.callback(lease.close)
        original_bytes = path.read_bytes()
        previous = read_json(path)
        data = read_json(path_for(root, RUN_ID, '.input.json'))['dataset']
        migrated, summary = prepare_recovery(previous, data)
        if args.apply:
            # Same-directory backup retains access to the unchanged append-only
            # artifact DB. Exclusive creation never replaces an earlier backup.
            backup = path.with_name(path.name + '.before-v6-recovery.bak')
            if path.read_bytes() != original_bytes:
                raise ValueError('Checkpoint changed during recovery; nothing was written.')
            with backup.open('xb') as output:
                output.write(original_bytes)
                output.flush()
                import os
                os.fsync(output.fileno())
            migrated['policy_migrations'][-1].update(backup_file=backup.name,
                backup_sha256=hashlib.sha256(original_bytes).hexdigest())
            write_snapshot(path, migrated)
            cache_summary(path, migrated)
            summary.update(applied=True, backup=str(backup))
        else:
            summary['applied'] = False
        print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
