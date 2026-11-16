"""Freeze a balanced 100-question development cohort; no provider/tokenizer calls."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from LongMemEval import TYPES, sha, validate_dataset


def select(data):
    validate_dataset(data)
    selected = set()
    def length(case):
        return sum(len(m['content']) for session in case['haystack_sessions'] for m in session)
    def spread(pool, count):
        pool = sorted(pool, key=lambda c: (length(c), c['question_id']))
        if len(pool) < count:
            raise ValueError('Insufficient cases for the fixed baseline quotas.')
        if count == 1:
            return [pool[len(pool) // 2]]
        return [pool[i * (len(pool) - 1) // (count - 1)] for i in range(count)] if count else []
    for kind in TYPES:
        quota = 16 if kind in ('single-session-preference', 'knowledge-update') else 17
        pool = [c for c in data if c['question_type'] == kind]
        abstention = [c for c in pool if '_abs' in c['question_id']]
        abstention_quota = 3 if abstention else 0
        chosen = spread(abstention, abstention_quota)
        chosen += spread([c for c in pool if '_abs' not in c['question_id']], quota - abstention_quota)
        selected.update(c['question_id'] for c in chosen)
    return [c for c in data if c['question_id'] in selected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', required=True)
    parser.add_argument('--dataset-revision', required=True)
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    raw = Path(args.dataset).read_bytes()
    data = json.loads(raw.decode('utf-8-sig'))
    selected = select(data)
    ids = [c['question_id'] for c in selected]
    lengths = [sum(len(m['content']) for session in c['haystack_sessions'] for m in session) for c in selected]
    manifest = dict(version=1, name='longmemeval-s-development-baseline100-v1',
        variant='s_cleaned', purpose='development baseline; separate held-out evaluation required',
        dataset_revision=args.dataset_revision, source_file_sha256=hashlib.sha256(raw).hexdigest(),
        dataset_sha256=sha(data), selected_ids=ids, selected_ids_sha256=sha(ids),
        selection_policy='16 preference/update; 17 each other type; 3 abstentions per available type; evenly spaced history-character ranks within type/abstention strata; ties by question ID; original dataset output order',
        length_measure='sum of message-content Unicode characters; proxy, not provider tokens',
        selected_count=len(ids), by_question_type=dict(Counter(c['question_type'] for c in selected)),
        abstention_count=sum('_abs' in c['question_id'] for c in selected),
        abstention_by_question_type=dict(Counter(c['question_type'] for c in selected if '_abs' in c['question_id'])),
        selected_history_chars=dict(min=min(lengths), max=max(lengths)))
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    paths = [output/'baseline100-ids.json', output/'baseline100-manifest.json']
    if any(p.exists() for p in paths):
        raise ValueError('Baseline files already exist; choose a new directory.')
    for path, value in zip(paths, (ids, manifest)):
        with path.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'selected_ids'}, indent=2))


if __name__ == '__main__':
    main()
