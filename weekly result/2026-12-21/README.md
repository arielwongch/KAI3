# KAI3 weekly results | 21 December 2026

**Keep paired retrieval for historical QA. Test memory for personalization and task learning separately.** A fixed list of dated events helped with dates and plans, but no fixed memory matched query-specific access to original dialogue.

## What we tried

[LD-Agent](https://arxiv.org/abs/2406.05925) separates persona and event modeling. [MemoryBank](https://arxiv.org/abs/2305.10250) synthesizes user characteristics across conversations and models forgetting. We adapted the separation of traits and events. We did not reproduce their complete systems or test forgetting.

We split ten histories into 63 consecutive blocks and extracted two lists from each before seeing questions. Profiles record interests, goals, relationships and personal details. Episodes record events, dates and plans. Mixed memory alternates between the two. The writer ranks notes within each block and the packer rotates across blocks before restoring chronological order. We verified that all 20 questions per conversation received identical notes in each arm. The reader never searched the transcript.

## Results

| Memory | Overall | Answerable | Multi-hop | Temporal | Early only | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| Denominator | 200 | 159 | 41 | 41 | 59 | |
| Full context | 153 | 113 | 29 | 32 | 45 | Different tokenizer |
| Repeated compaction | 81 | 42 | 11 | 9 | 9 | 3,232 |
| Paired retrieval | 130 | 89 | 14 | 26 | 35 | 3,200 |
| Profiles | 74 | 33 | 6 | 8 | 14 | 3,088 |
| Episodes | 88 | 47 | 9 | 19 | 20 | 3,076 |
| Mixed | 88 | 47 | 10 | 16 | 23 | 3,128 |

All three fixed memories scored 41/41 on adversarial questions. Their answerable scores expose the recall gap. Each received the same per-history cap as the earlier repeated run. The other methods are [historical controls](../2026-12-20/archive-memory/README.md) on the same questions.

## What we learned

1. **The memory's purpose affects what survives.** In conv-41 question 11 the profile remembered a school career fair but omitted "last weekend." The episode kept that phrase and answered correctly. In conv-50 question 5 the profile captured Dave's love of classic cars and supported a preference inference when paired retrieval abstained. Neither example establishes general personalization performance.
2. **The reader budget limits a rich memory.** Among 156 questions with annotated evidence, the profile lists cited every source ID for 64 before packing and 42 afterward. Episodes went from 95 to 61. The combined lists went from 129 to 57. Source IDs show which turns the model cited. A note can omit the relevant detail or cite a related turn. These figures do not measure semantic fidelity.
3. **Equal scores hide complementary behavior.** Episodes and mixed each beat the other on 13 questions. Across all three variants, at least one fixed memory answered 13 questions missed by paired retrieval. That is a retrospective count. A system would need a way to recognize those cases without seeing the answer.
4. **There is no free write-time shortcut here.** Joint extraction consumed 993,741 tokens in 63 accepted calls plus 523,735 tokens in 38 incomplete calls, totaling 1,517,476 tokens. The initial 8,192-token generation cap included reasoning. After increasing it to 32,768 the remaining 57 blocks completed. The code now stops on a length failure instead of repeatedly spending the same allowance. The 600 fresh reader answers and 602 judge calls, including two retries, are separate from build cost.

The pilot uses one build and one model judge on ten previously evaluated histories. No production changes. Thirteen unit tests passed. Generation and question answering used the configured paid provider. All output CSV files were verified against the local originals.

## Next designs beyond conversational search

| Direction | Mechanism | Experiment and failure signal |
|---|---|---|
| Personalization over time | [MemoryBank](https://arxiv.org/abs/2305.10250) models reinforcement and forgetting. | Introduce a preference, reverse it, then ask for a decision after unrelated dialogue. Measure stale choices, correct historical answers and unsupported assumptions separately. |
| Procedural memory | [Voyager](https://arxiv.org/abs/2305.16291) saves reusable executable skills. | Give a sandboxed agent repeated data-cleaning tasks on different files. Compare verified reusable routines with plain conversation history. Measure held-out task success, tool calls and incorrect reuse. |
| Learning from mistakes | [Reflexion](https://arxiv.org/abs/2303.11366) stores verbal lessons after feedback. | Compare a short lesson against a retry with the same feedback and equal attempts. Score recurrence of the same error on new tasks. Never feed LoCoMo gold answers into the bank. |
| Neural memory | [Titans](https://arxiv.org/abs/2501.00663) uses a learned memory module alongside attention. | A separate research track requiring a trainable model. Measure long-delay recall, update cost and interference with earlier skills. The current hosted reader does not expose model internals. |

**Recommended next study:** compare no memory, written lessons, reusable routines and both together on held-out tasks. Freeze examples and unit tests before training. Keep tool-call and retry budgets equal. This tests whether experience improves future behavior, a capability historical dialogue QA cannot establish.

[Implementation and reproduction](../../experiments/archive_memory/BANKS.md) | [Scores](bank-scores.csv) | [Paired comparisons](bank-paired.csv) | [Source coverage](bank-sources.csv) | [Usage](bank-metrics.csv) | [Construction costs](bank-build.csv)

## A1 | Unified leaderboard

[Results and measurement notes](leaderboard/README.md) cover 47 configurations. [Open the sortable leaderboard](leaderboard/index.html).

## A2 | Paired retrieval failures

[All 70 misses reviewed](paired-failures/README.md). The [24 focused checks](paired-failures/retrieval-checks.csv) isolate cases with a missing clue and a successful full-history answer.

## A3 | Fixed context budgets

[Results and curves](context-budgets/README.md) show 52.5%, 65.5% and 71% accuracy at 1,200, 3,200 and 6,000 tokens respectively.

## A4 | LongMemEval transfer

[Paired retrieval on the matched 50-question development set](longmemeval/README.md) scored 42/50 at 3,200 tokens and 45/50 at 6,000. The A1 leaderboard is the historical snapshot before this evaluation.

## A5 | Second-pass retrieval

[Three local strategies across 250 questions](iterative-retrieval/README.md) tested discovery and evidence loss at 3,200 tokens. Keep paired retrieval as the default. New reader accuracy remains unmeasured.

## A6 | Adaptive evidence replacement

[Conditional swaps on 250 questions](adaptive-replacement/README.md) recovered two LoCoMo evidence sets. The 400-token allowance excluded all four previous LongMemEval lexical recoveries.

## A7 | Variable-size replacement

[One-pair swaps across 250 questions](variable-replacement/README.md) recovered all four long lexical clues when the first feasible pair was accepted. The novelty requirement rejected two.

## A8 | Semantic reranking

[Matched ranking comparison](semantic-reranking/README.md) tied adjacent retrieval on LoCoMo and demoted all four previous LongMemEval lexical recoveries.

## A9 | Adaptive retrieval routing

[Question-based routing and wider discovery](adaptive-routing/README.md) preserved all four LongMemEval lexical recoveries. Expanding the search found missing clues in 29 of 53 LoCoMo misses.

## A10 | Multi-evidence retrieval and packing

[One versus two incoming pairs](multi-evidence/README.md) gained one net LoCoMo case and tied LongMemEval. Fixing the first choice prevented all three feasible two-pair recoveries.

## A11 | Joint evidence selection

[Joint scoring and case analysis](joint-selection/README.md) preserved the four LongMemEval recoveries but ranked all three required LoCoMo combinations too low.

## A12 | Learned relevance scoring

[Cross-encoder scores, ranks and hybrid retrieval](learned-relevance/README.md) reached 106/156 LoCoMo and 30/42 LongMemEval complete evidence sets using rank weighting.

## A13 | Joint cross-encoder scoring

[Matched scoring, order sensitivity and cost](joint-encoder/README.md) found no net coverage gain from scoring two passages together. Keep independent ranking as the research baseline.

## A14 | Multi-granularity retrieval

[Turn, pair and session retrieval](granularity/README.md) uncovered all missing evidence in nine previously incomplete LoCoMo pools. Only one survived packing. Mixed and turn retrieval reached 106/156 and 31/42.

## A15 | Source-aware evidence selection

[Agreement and diversity tests](source-aware/README.md) gained no complete evidence sets. The combined rule lost one case per dataset. Capping replacement costs preserved A14 coverage in the follow-up.

## A16 | Single-message and adaptive packing

[Message selection and companion checks](message-packing/README.md) reached 107/156 LoCoMo and 39/42 LongMemEval complete evidence sets. First-message and keyword controls each reached 38/42 on LongMemEval.

## A17 | Answer accuracy on fresh histories

[Seven methods on 50 fresh LongMemEval cases](answer-transfer/README.md) found 42/50 correct for both learned single-message and whole-pair packing. Keyword overlap and 6,000-token retrieval each scored 43/50. All methods abstained correctly on 8/8.
