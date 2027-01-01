# LoCoMo diagnostic pilot

See [completed results](RESULTS.md) and the [historical disagreement review](review.md).

Run `python experiments/locomo_diagnostic/prepare.py` from the repository root. Outputs in `instance/locomo_diagnostic` are regenerated. Copy disagreements.csv before annotating it. The CSV uses original QA indices. For the derived dataset, indices.json maps [sample ID, derived index, original index]. Preserve that mapping for analysis. The benchmark must use --all-conversations --question-limit 20 with --dataset instance/locomo_diagnostic/dataset.json.

## Historical evidence

The six November reports in data/result share 100 questions, all judged. Per conversation they use original indices 0 through 9. Of 100 questions, 73 cite session 1 or 2. Category counts are 41, 43, 14, 2, 0. Full context scored 72 with incomplete prompt provenance.

| Mode | Target | Correct | Mean reader memory tokens | Operations | Weighted output/input |
|---|---:|---:|---:|---:|---:|
| Once | 25% | 55 | 2840 | 10 | 8.6% |
| Once | 50% | 61 | 3905 | 10 | 11.8% |
| Once | 75% | 51 | 3346 | 10 | 10.2% |
| Repeated | 25% | 36 | 4089 | 59 | 20.3% |
| Repeated | 50% | 51 | 4811 | 70 | 34.4% |
| Repeated | 75% | 46 | 4931 | 89 | unavailable |

Repeated ratios count rewritten tokens each time. Some runs resumed. Prompt digest prefixes are 5607ce for once, bcc6cf for repeated and 3ce78f for current recent_b. Avoid causal interpretations.

## Original test plan

1. Review the 24 disagreements at 50%. Compare source turns, the actual final reader context and prediction. Label missing evidence, distorted evidence, reader error, disputed judgment or ambiguous source. For temporal questions check event time separately from session date. Trace verified facts through committed replacements using spec/benchmark/compaction_evaluation.md where artifacts exist. Record the first loss and whether the event ever entered the summary.
2. Freeze the derived 200 questions across all runs. These are new questions on the same histories. One conversation lacks category 3, so the other categories receive one extra case each. Run full context, one-shot 50% and repeated 50% with the same current model, answer settings and judge. Keep the 8000-token reader cap for both compactors and 6400 trigger for repeated. Freeze the compressor prompt across both. Use fresh builds. Report category 5 abstention separately.
3. If time anchors disappear, test a bounded dated event list updated alongside the repeated summary. Store speaker, event, session date, original time phrase and source ID. Keep plans distinct from completed events. Reserve 15% of the same replacement allowance for notes as a pilot choice. Count notes toward trigger and reader budget. Compare against same-size plain notes. Never select notes using questions or evidence labels.
4. If evidence survives but is missed, test chronological rendering of the same facts before adding storage. If losses exceed note capacity, compare retrieval of original dated turns against notes alone, charging retrieved tokens against the reader budget and reporting archive and retrieval costs separately.

Report paired wins and losses per conversation, category accuracy, measured reader tokens, rewrite counts, retries, total write tokens and latency. Repeat promising conditions with independent builds. Require improvement across histories without worse unsupported answers or increased reader budget before promotion. Confirm on separate histories. Ten conversations limit generalization.

Design references include [Anthropic on structured notes](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) and [LongMemEval on granularity and time-aware search](https://arxiv.org/abs/2410.10813).

