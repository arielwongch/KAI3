"""Screen compaction prompts on one LongMemEval history, with early stopping."""

import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

from compaction_prompt_trial import ROOT, VARIANTS, candidate_prompt, recent_changes_prompt


PERCENTAGES = (75, 50, 25)
DEFAULT_VARIANTS = ('baseline', 'limit_recent_changes', 'limit_merge_topics', 'limit_four_lists')
TRIAL_TOLERANCE_PERCENT = 10


def run_condition(entries, tokenizer, variant, percent, trigger, *, replay=False,
                  capture_cycles=(), checkpoints=False):
    import Compaction as compaction
    from API import call_api
    from LongMemEval import MEMORY_ASSERTIONS
    from ExperimentRecording import get
    from openai import APIError
    from RequestPolicy import fatal_provider_error

    build_request = compaction.build_compaction_request

    def build_variant(source, *, target_tokens, acceptance_limit, best_draft=None, requested_tokens=None):
        def render(target, control_goal):
            baseline, working_goal = recent_changes_prompt(target, control_goal)
            if variant in ('baseline', 'limit_recent_changes'):
                return baseline, working_goal
            return candidate_prompt(variant, baseline, control_goal, target)

        prompt, user_input, goal = build_request(
            source, target_tokens=target_tokens, acceptance_limit=acceptance_limit,
            best_draft=best_draft, requested_tokens=requested_tokens, render_prompt=render)
        return prompt + MEMORY_ASSERTIONS, user_input, goal

    memory = compaction.Compaction(tokenizer=tokenizer, compressor=call_api, retain_percent=percent,
                                   compaction_mode='one_shot' if replay else 'repeated', compaction_trigger_tokens=trigger,
                                   memory_context_tokens=trigger)
    status, reason = 'passed', None
    seen = 0
    snapshots = {}
    frozen = []
    with patch.object(compaction, 'build_compaction_request', build_variant), patch.object(
            compaction, 'COMPACTION_TOLERANCE_PERCENT', TRIAL_TOLERANCE_PERCENT):
        for index, entry in enumerate(entries, 1):
            try:
                memory.write(entry)
                if replay and index == len(entries):
                    memory.compact()
            except (ValueError, APIError) as error:
                if len(memory.events) == seen or fatal_provider_error(error):
                    raise
                status, reason = 'failed', str(error) if isinstance(error, ValueError) else type(error).__name__
            if checkpoints and status == 'passed' and index in (len(entries) // 2, len(entries)):
                snapshots['final' if index == len(entries) else 'middle'] = memory.render(memory.retrieve())
            for number in capture_cycles:
                if seen < number <= len(memory.events):
                    event = memory.events[number - 1]
                    source = get(memory.audit_archive, event['source_artifact'], 'compaction-source')
                    frozen.append(dict(cycle=number, source=source['rendered_text'],
                                       target=event['target_tokens'], allowance=event['acceptance_limit_tokens']))
            seen = len(memory.events)
            if status == 'failed' or (capture_cycles and seen >= max(capture_cycles)):
                break

    if not memory.events:
        status, reason = 'failed', 'This history never reached the compaction trigger.'
    return dict(
        **({'snapshots': snapshots} if checkpoints else {}),
        **({'frozen': frozen} if capture_cycles else {}),
        status=status, reason=reason, ingested_messages=memory.ingested_entries,
        compactions=memory.depth, attempts=sum(len(event['attempts']) for event in memory.events),
        final_tokens=tokenizer.count(memory.render(memory.retrieve())),
        events=[{key: event.get(key) for key in (
            'reason', 'status', 'committed', 'before_tokens', 'target_tokens', 'acceptance_limit_tokens',
            'after_tokens', 'seconds', 'stop_reason',
        )} | {'attempts': [{key: attempt.get(key) for key in (
            'status', 'requested_tokens', 'after_tokens', 'max_output_tokens', 'tokens', 'validation_error',
        )} for attempt in event['attempts']]} for event in memory.events],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=ROOT / 'data/longmemeval/longmemeval_s_cleaned.json')
    parser.add_argument('--question-id', default='4f54b7c9')
    parser.add_argument('--variants', choices=VARIANTS, nargs='+', default=DEFAULT_VARIANTS)
    parser.add_argument('--trigger', type=int, default=10000)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--execute', action='store_true', help='Make paid DeepSeek requests.')
    parser.add_argument('--resume', action='store_true', help='Reuse saved conditions in the selected report.')
    args = parser.parse_args()
    if args.trigger < 1 or len(set(args.variants)) != len(args.variants):
        parser.error('Use a positive trigger and distinct prompts.')
    if (args.execute or args.resume) and args.output is None:
        parser.error('--execute and --resume require --output.')

    sys.path.insert(0, str(ROOT / 'src'))
    from Compaction import COMPACTION_RETRY_POLICY, Compaction, digest, get_provider_tokenizer
    from Diagnostics import memory_reasoning_effort
    from filelock import FileLock, Timeout
    from LongMemEval import MEMORY_ASSERTIONS, history_entries, validate_dataset

    data = json.loads(args.dataset.read_text(encoding='utf-8-sig'))
    selected = [case for case in data if case.get('question_id') == args.question_id]
    del data
    if len(selected) != 1:
        parser.error('Expected exactly one matching LongMemEval question.')
    entries = list(history_entries(validate_dataset(selected)[0]))
    tokenizer = get_provider_tokenizer()
    text = Compaction.render(entries)
    schedule = [(variant, percent) for variant in args.variants for percent in PERCENTAGES]
    plan = dict(
        type='plan', mode='repeated', question_id=args.question_id, source_sha256=digest(text),
        source_tokens=tokenizer.count(text), messages=len(entries), trigger_tokens=args.trigger,
        variants=list(args.variants), retain_percentages=list(PERCENTAGES), tokenizer=tokenizer.identity,
        model='deepseek-flash', reasoning_effort=memory_reasoning_effort.get(),
        retry_policy=COMPACTION_RETRY_POLICY, stop_on_failure=True, tolerance_percent=TRIAL_TOLERANCE_PERCENT,
        trial_sha256=digest([Path(__file__).read_text(encoding='utf-8'),
                             Path(__file__).with_name('compaction_prompt_trial.py').read_text(encoding='utf-8'),
                             MEMORY_ASSERTIONS]),
    )

    def prior_rows():
        if not args.resume:
            return []
        with args.output.open(encoding='utf-8') as report:
            if json.loads(report.readline()) != plan:
                raise ValueError('Saved plan differs from this trial.')
            rows = [json.loads(line) for line in report]
        keys = [(row['variant'], row['retain_percent']) for row in rows]
        if keys != schedule[:len(keys)] or any(row['status'] not in ('passed', 'failed', 'skipped') for row in rows):
            raise ValueError('Saved conditions are out of sequence.')
        return rows

    print(json.dumps(plan, indent=2), flush=True)
    try:
        if not args.execute:
            print(f'{len(prior_rows())} saved / {len(schedule)} planned conditions. No DeepSeek calls made.')
            return
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(args.output.resolve()) + '.lock', timeout=0):
            rows = prior_rows()
            failed = {row['variant'] for row in rows if row['status'] == 'failed'}
            with args.output.open('a' if args.resume else 'x', encoding='utf-8') as report:
                if not args.resume:
                    print(json.dumps(plan), file=report, flush=True)
                for variant, percent in schedule[len(rows):]:
                    print(f'{variant} / {percent}%', flush=True)
                    if variant in failed:
                        result = dict(status='skipped', reason='A higher percentage failed.')
                    else:
                        result = run_condition(entries, tokenizer, variant, percent, args.trigger)
                        if result['status'] == 'failed':
                            failed.add(variant)
                    row = dict(type='condition', variant=variant, retain_percent=percent, **result)
                    print(json.dumps(row, ensure_ascii=False), file=report, flush=True)
                    print(f"  {row['status']}" + (f" ({row['reason']})" if row['reason'] else ''), flush=True)
    except Timeout:
        parser.error('Another process is using this report.')
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
