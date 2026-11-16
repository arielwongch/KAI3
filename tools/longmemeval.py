"""Prepare/run LongMemEval, export predictions, import official judgments, compare.

Run from any directory. Provider calls require run --execute. Prepared and completed
reports use a separate LongMemEval schema, not the LoCoMo browser comparison schema.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


def read(path):
    from BenchmarkStore import read_json
    return read_json(path)


def require_new(path):
    if Path(path).exists():
        raise ValueError('Output exists; choose a new path or explicitly resume the run.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    run = commands.add_parser('run', help='Prepare a report; --execute runs paid requests.')
    run.add_argument('--dataset', required=True)
    run.add_argument('--variant', choices=['s_cleaned', 'm_cleaned', 'oracle'], required=True)
    run.add_argument('--dataset-revision', required=True, help='Exact dataset commit or local version identifier.')
    run.add_argument('--condition', required=True, help='JSON object of KAI3 memory-module controls.')
    run.add_argument('--question-ids', help='JSON array of fixed development/evaluation question IDs.')
    run.add_argument('--repeat', type=int, default=1)
    run.add_argument('--output', required=True)
    run.add_argument('--execute', action='store_true')
    run.add_argument('--resume', action='store_true')
    run.add_argument('--skip-judge', action='store_true', help='Save answers for the official evaluator.')
    export = commands.add_parser('export', help='Write official question_id/hypothesis JSONL.')
    export.add_argument('--report', required=True)
    export.add_argument('--output', required=True)
    labels = commands.add_parser('import-labels', help='Join official judgments to exact saved predictions.')
    labels.add_argument('--report', required=True)
    labels.add_argument('--labels', required=True)
    labels.add_argument('--evaluator-model', required=True)
    labels.add_argument('--evaluator-revision', required=True, help='Pinned official evaluator commit.')
    labels.add_argument('--output', required=True)
    comparison = commands.add_parser('compare', help='Paired within-repeat comparison with confidence interval.')
    comparison.add_argument('--left', required=True)
    comparison.add_argument('--right', required=True)
    comparison.add_argument('--resamples', type=int, default=2000)
    comparison.add_argument('--seed', type=int, default=0)
    comparison.add_argument('--output', required=True)
    args = parser.parse_args()
    from BenchmarkStore import atomic_json, write_snapshot, Lease
    from LongMemEval import LongMemEvalRun, predictions, import_official_labels, compare, validate_report
    if args.command == 'run':
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        lease = Lease(target.with_name(target.name + '.lease'))
        try:
            if not args.resume:
                require_new(args.output)
            run = LongMemEvalRun(read(args.dataset), read(args.condition), variant=args.variant,
                dataset_revision=args.dataset_revision,
                source_file_sha256=hashlib.sha256(Path(args.dataset).read_bytes()).hexdigest(),
                repeat=args.repeat, question_ids=read(args.question_ids) if args.question_ids else None,
                report=read(args.output) if args.resume else None)
            run.save = lambda report: write_snapshot(args.output, report)
            if args.execute:
                run.run(evaluate=not args.skip_judge)
            else:
                run.persist()
                print('Prepared report. No provider calls made. Add --resume --execute to run it.')
            print(json.dumps(run.report['summary'], indent=2))
        finally:
            lease.close()
    else:
        require_new(args.output)
        if args.command == 'export':
            report = read(args.report)
            validate_report(report)
            rows = predictions(report)
            if not rows:
                raise ValueError('Report has no predictions to export.')
            target = Path(args.output)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('x', encoding='utf-8') as output:
                for row in rows:
                    output.write(json.dumps(row, ensure_ascii=False) + '\n')
            print(f'Exported {len(rows)}/{len(report["cases"])} selected instances; failures remain in the report.')
        elif args.command == 'import-labels':
            rows = [json.loads(line) for line in Path(args.labels).read_text(encoding='utf-8-sig').splitlines() if line.strip()]
            write_snapshot(args.output, import_official_labels(read(args.report), rows,
                           args.evaluator_model, args.evaluator_revision))
        else:
            atomic_json(args.output, compare(read(args.left), read(args.right), args.resamples, args.seed))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        raise SystemExit(str(error))
