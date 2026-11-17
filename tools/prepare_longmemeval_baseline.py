"""Freeze a balanced 50- or 100-question development cohort; no provider/tokenizer calls."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from LongMemEval import TYPES, sha, validate_dataset


def select(data, size=100, required_ids=()):
    validate_dataset(data)
    if size not in (50, 100):
        raise ValueError('Baseline size must be 50 or 100.')
    required_ids = list(required_ids)
    if (len(set(required_ids)) != len(required_ids)
            or set(required_ids) - {c['question_id'] for c in data}):
        raise ValueError('Required IDs must be unique known candidate IDs.')
    selected = set(required_ids)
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
        quota = ((16 if kind in ('single-session-preference', 'knowledge-update') else 17)
                 if size == 100 else (9 if kind in ('single-session-user', 'single-session-assistant') else 8))
        pool = [c for c in data if c['question_type'] == kind]
        abstention = [c for c in pool if '_abs' in c['question_id']]
        abstention_quota = (3 if size == 100 else 2) if abstention else 0
        for is_abs, count in ((True, abstention_quota), (False, quota - abstention_quota)):
            stratum = [c for c in pool if ('_abs' in c['question_id']) == is_abs]
            forced = [c for c in stratum if c['question_id'] in selected]
            if len(forced) > count:
                raise ValueError('Required questions exceed the balanced stratum quota.')
            selected.update(c['question_id'] for c in spread(
                [c for c in stratum if c['question_id'] not in selected], count - len(forced)))
    return [c for c in data if c['question_id'] in selected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', required=True)
    parser.add_argument('--dataset-revision', required=True)
    parser.add_argument('--output-dir', required=True)
    parser.add_argument('--size', type=int, choices=(50, 100), default=100)
    parser.add_argument('--candidate-ids', help='Optional fixed parent cohort JSON array.')
    parser.add_argument('--include-ids', help='Required question IDs within the balanced quotas.')
    args = parser.parse_args()
    raw = Path(args.dataset).read_bytes()
    data = json.loads(raw.decode('utf-8-sig'))
    validate_dataset(data)
    candidates = json.loads(Path(args.candidate_ids).read_text(encoding='utf-8')) if args.candidate_ids else None
    if candidates is not None and (not isinstance(candidates, list) or not candidates
            or any(not isinstance(i, str) for i in candidates) or len(set(candidates)) != len(candidates)
            or set(candidates) - {c['question_id'] for c in data}):
        raise ValueError('Candidate IDs must be unique known IDs.')
    required = json.loads(Path(args.include_ids).read_text(encoding='utf-8')) if args.include_ids else []
    pool = [c for c in data if candidates is None or c['question_id'] in set(candidates)]
    selected = select(pool, args.size, required)
    ids = [c['question_id'] for c in selected]
    lengths = [sum(len(m['content']) for session in c['haystack_sessions'] for m in session) for c in selected]
    manifest = dict(version=1, name=f'longmemeval-s-development-baseline{args.size}-v1',
        variant='s_cleaned', purpose='development baseline; separate held-out evaluation required',
        dataset_revision=args.dataset_revision, source_file_sha256=hashlib.sha256(raw).hexdigest(),
        dataset_sha256=sha(data), selected_ids=ids, selected_ids_sha256=sha(ids),
        selection_policy=('16 preference/update; 17 each other type; 3 abstentions per available type' if args.size == 100 else '9 user/assistant; 8 each other type; 2 abstentions per available type') + '; retain required IDs; fill remaining quotas at evenly spaced history-character ranks within type/abstention strata; ties by question ID; original dataset output order',
        length_measure='sum of message-content Unicode characters; proxy, not provider tokens',
        selected_count=len(ids), by_question_type=dict(Counter(c['question_type'] for c in selected)),
        abstention_count=sum('_abs' in c['question_id'] for c in selected),
        abstention_by_question_type=dict(Counter(c['question_type'] for c in selected if '_abs' in c['question_id'])),
        selected_history_chars=dict(min=min(lengths), max=max(lengths)))
    if args.size == 100 and candidates is None and not required:
        manifest['selection_policy'] = '16 preference/update; 17 each other type; 3 abstentions per available type; evenly spaced history-character ranks within type/abstention strata; ties by question ID; original dataset output order'
    if candidates is not None or required:
        manifest.update(candidate_ids_sha256=sha(candidates) if candidates is not None else None,
                        required_ids=required)
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    paths = [output/f'baseline{args.size}-ids.json', output/f'baseline{args.size}-manifest.json']
    if any(p.exists() for p in paths):
        raise ValueError('Baseline files already exist; choose a new directory.')
    for path, value in zip(paths, (ids, manifest)):
        with path.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'selected_ids'}, indent=2))


if __name__ == '__main__':
    main()
