# Compaction results: one-shot versus repeated

Analysis date: 17 November 2026.

One-shot at 50% requested retention has the highest observed accuracy (61/100). One-shot outperforms repeated compaction at each matched requested retention setting in these saved runs. These are exploratory results from resumed runs with different source-code versions, rather than a controlled causal comparison.

All six runs evaluated the same 100 questions and references from 10 LoCoMo conversations. All 100 questions were answered and judged in each run. Dataset and question-manifest hashes, answer/judge prompt hashes, and recorded answer/judge/memory model identifiers match; all three model roles use `deepseek-flash`.

## Overall results

| Mode | Requested retention | Correct / 100 | Known API tokens (lower bound) | Compaction attempts | Recorded runtime (min) | Resumes |
|---|---:|---:|---:|---:|---:|---:|
| One-shot | 25% | 55 | >=716,531 | 11 | 58.3 | 1 |
| One-shot | 50% | 61 | >=892,899 | 11 | Unavailable | 4 |
| One-shot | 75% | 51 | >=779,348 | 13 | 89.6 | 4 |
| Repeated | 25% | 36 | >=2,754,198 | 158 | 148.0 | 4 |
| Repeated | 50% | 51 | >=2,770,810 | 150 | 156.8 | 2 |
| Repeated | 75% | 46 | >=5,294,542 | 340 | 333.7 | 12 |

API tokens include recorded memory preparation and answering, exclude judging, and include retained rebuild/retry history. Every run has missing request usage; none has a complete API-token total. The figures above are lower bounds, so their ratios cannot establish exact cost savings. Missing request counts are 12, 10, 26, 5, 18, and 27 in table order. Token counts are not monetary costs.

Runtime is the sum of recorded preparation, retrieval, and answer durations, excluding judging. It includes resumed builds and is not elapsed wall-clock duration; questions may run concurrently. One-shot 50% lacks timing for one of its 16 recorded builds, so its total is unavailable.

## Accuracy by question type

| Mode | Requested retention | Multi-hop (41) | Temporal (43) | Open-domain (14) | Single-hop (2) |
|---|---:|---:|---:|---:|---:|
| One-shot | 25% | 65.9% | 51.2% | 28.6% | 100.0% |
| One-shot | 50% | 58.5% | 72.1% | 28.6% | 100.0% |
| One-shot | 75% | 61.0% | 53.5% | 14.3% | 50.0% |
| Repeated | 25% | 39.0% | 37.2% | 14.3% | 100.0% |
| Repeated | 50% | 58.5% | 51.2% | 21.4% | 100.0% |
| Repeated | 75% | 43.9% | 51.2% | 28.6% | 100.0% |

There are no category-5 adversarial questions in this selected set, although category 5 was enabled in the configuration. Single-hop has only two examples and cannot support a reliable conclusion.

## Interpretation

1. **One-shot is the strongest candidate for the next controlled experiment.** At requested retentions of 25%, 50%, and 75%, its accuracy exceeds repeated compaction by 19, 10, and 5 percentage points. On matched questions, one-shot alone answers 24/17/15 correctly versus 5/7/10 answered correctly only by repeated compaction, respectively. This describes the observed runs; it does not isolate the effect of compaction mode.

2. **The best observed setting is 50%, but higher requested retention does not consistently improve accuracy.** One-shot accuracy is 55% -> 61% -> 51%; repeated accuracy is 36% -> 51% -> 46%. One-shot 50% gains nine temporal answers over one-shot 25% (31 versus 22) while losing three multi-hop answers (24 versus 27), producing the net six-answer gain. This suggests different question types respond differently to summarization, although individual examples need review.

3. **Repeated compaction is consistent with cumulative information loss, but the runs do not prove that mechanism.** Multi-hop accuracy drops from 65.9% to 39.0% at 25% requested retention when moving from one-shot to repeated compaction. Repeated summaries may lose relationships or facts across successive rewrites. Source versions, memory prompts, tokenizers, triggers, and recovery history also differ, so inspect lost facts before attributing the accuracy gap to repeated rewriting.

4. **Repeated compaction recorded substantially more generation work.** Its compaction-attempt counts are 158, 150, and 340, versus 11, 11, and 13 for one-shot. These are logical summarizer attempts, including validation retries, across retained build history; they are not counts of unique conversation compressions or all network attempts. The repeated 75% run has 35 builds, 12 resumes, and 25 failed compaction events, making its large recorded workload especially sensitive to recovery history. Final completion does not mean a failure-free execution.

5. **Nominal retention is a poor proxy for actual summary size in these one-shot runs.** Weighted measured source-to-output retention is 8.6%, 11.8%, and 10.2% for the nominal 25%, 50%, and 75% runs. The corresponding measured compression factors are 11.61x, 8.44x, and 9.85x. These use the historical WordPiece counts on one final committed operation per selected conversation, with complete 10-conversation coverage. They measure text-token reduction, not survival of facts. Do not interpret nominal 75% as preserving 75% of information. Repeated per-event retention applies to each changing active memory state and cannot be treated as a whole-history retention ratio.

6. **Open-domain remains weak.** Accuracy ranges from 14.3% to 28.6% (2-4 correct out of 14). More retained text alone does not resolve this weakness; inspect whether errors arise from missing facts, the answering model, or automated judgments.

## Comparison limits and next experiment

- Each condition has one recorded run on 10 conversation clusters, with 1-12 resumes. These runs are not independent repeated trials. No statistical significance or general superiority is established.
- The final source-code identity differs across all three one-shot runs and repeated 25%; repeated 50% and 75% share a final identity, but their retained histories differ. Memory-prompt hashes differ between the modes.
- One-shot uses historical WordPiece context counts; repeated 25%/50% uses DeepSeek counts, and repeated 75% mixes both. Raw context-token averages are not directly comparable. API-reported usage is a separate measure and remains incomplete.
- All runs request an 8,000-token memory allowance, but the recorded counting basis changes. Repeated triggers are 6,400 tokens; one-shot configurations record 2,000, with one-shot compression occurring before QA. These configurations do not hold all policy dimensions constant.
- Current memory snapshots cover only 1-5 conversations depending on the run. Metrics that require all conversations must use retained successful builds; current-snapshot storage alone understates the cohort.

Rerun both modes on the same code version, tokenizer, answer/judge settings, dataset, and question selection, with a frozen memory-prompt policy and declared mode-specific triggers. Start with 50% requested retention, record achieved size and complete request usage, and repeat independent memory constructions. Review paired answer disagreements and facts lost at each compaction step. Include a matched full-context reference before making a claim about overall compaction benefit.

## Source runs

| Mode | Retention | Run ID |
|---|---:|---|
| one_shot | 25% | `08c13e6e-e7f3-474b-bb7e-71b170871225` |
| one_shot | 50% | `50c9c228-7630-48a4-9964-913c709859a3` |
| one_shot | 75% | `8be13813-59b5-46d4-b669-53940babf2c0` |
| repeated | 25% | `63216ea6-9662-410b-9fb5-540813e16c5b` |
| repeated | 50% | `cc8beacd-f051-4f57-9853-e0050347a4a6` |
| repeated | 75% | `50b659b0-bb2b-40ce-a6ed-8b2fd052f9d0` |

Derived metrics and per-question correctness are saved in [compaction-comparison-2026-11-17.json](compaction-comparison-2026-11-17.json). Source snapshots and their run-owned artifact archives were read locally and validated with the repository's `ResultAnalysis.enrich_report` implementation. No model calls were made.
