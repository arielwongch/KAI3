# A4 | Does paired retrieval transfer to LongMemEval?

**Yes on the 50-question development cohort.** Paired retrieval scored 42/50 at 3,200 tokens and 45/50 at 6,000. The strongest bounded historical control, 75% repeated compaction, scored 25/50. Full history scored 47/50. Keep 3,200 as the efficiency baseline and 6,000 as the higher-accuracy reference. Neither result establishes performance on unseen histories.

## Matched comparison

| Method | Correct | Answerable | Abstention | Mean reader context | Total answer API tokens | Mean answer seconds |
|---|---:|---:|---:|---:|---:|---:|
| Full context | 47/50 | 40/42 | 7/8 | 123,401 | 6,192,583 | 5.74 |
| Pairs 6,000 | 45/50 | 37/42 | 8/8 | 5,945 | 316,954 | 2.59 |
| Pairs 3,200 | 42/50 | 35/42 | 7/8 | 3,156 | 176,765 | 2.44 |
| Repeated 75% | 25/50 | 17/42 | 8/8 | 6,330 | 333,454 | 4.46 |
| Sliding window 100 | 13/50 | 5/42 | 8/8 | 9,981 | 512,874 | 3.72 |
| Question only | 8/50 | 0/42 | 8/8 | 0 | 10,086 | 1.93 |

The larger paired cap used 79% more answer API tokens than the smaller one. It won five questions, lost two, and tied on 43. The two-sided exact paired test gives p = 0.453. The sample is too small to conclude the larger cap reliably wins. Against repeated 75%, pairs at 6,000 gained 20 answers and lost none. Against full context they gained one and lost three. The smaller gap does not establish equivalence. The 6,000-token run used 94.9% fewer answer API tokens than full history, excluding indexing and judging.

## Where extra context helped

| Question type | 3,200 | 6,000 | Full history |
|---|---:|---:|---:|
| Single-session user | 7/9 | 7/9 | 9/9 |
| Single-session assistant | 9/9 | 9/9 | 9/9 |
| Personalization | 8/8 | 7/8 | 7/8 |
| Multi-session | 5/8 | 8/8 | 7/8 |
| Temporal reasoning | 5/8 | 6/8 | 7/8 |
| Knowledge updates | 8/8 | 8/8 | 8/8 |

Type scores include abstentions. On the six answerable multi-session questions, both caps reached all cited sessions for every question. Only one of six at 3,200 included every marked message, versus six of six at 6,000. Accuracy rose from 4/6 to 6/6. For example, a FreshMart question needed both the points balance and the discount conversion. The larger context included both. The third multi-session gain came from correctly abstaining.

Across 42 answerable questions, coverage of every relevant session rose from 39 to 41. Coverage of every marked message rose from 26 to 36. Session access alone would substantially overstate how much evidence the reader received. The six answerable temporal questions remain challenging, with 3/6 and 4/6 correct respectively.

## Review of the five misses at 6,000

| Question ID | What happened | Proposed check |
|---|---|---|
| 5d3d2817 | A previous job was mentioned incidentally inside a software comparison. The pair ranked 29th of 259 and was absent. | Search separately for occupation, role and employment history. |
| 5e1b23de | The workshop attendance pair ranked tenth but did not fit. The reader lacked its date. | Compare whole pairs with targeted short message excerpts, preserving dates. |
| b86304ba | The top pair said a flea market item tripled in value. The reader hesitated to identify it as the sunset painting. Both caps quoted the multiplier, but the judge accepted only the smaller cap. | Check entity linkage and blind regrading. |
| 09d032c9 | Both answers mentioned power banks while declining to give battery advice. Only the smaller cap was accepted. | Audit rubric consistency and test a reader that applies recorded preferences. |
| 0bc8ad93 | A January museum lecture was supplied. The note does not explicitly establish whether the user went alone. | Review attribution and the reference's inference from silence. |

## Design decision

Both benchmarks favor search over repeated compaction for these historical QA tasks. The context trade-off is consistent with [A3](../context-budgets/README.md), where increasing the cap raised LoCoMo accuracy from 65.5% to 71%. Raw scores across benchmarks use different questions, readers and rubrics and should remain separate.

**A5 should test a targeted second retrieval pass within 3,200 tokens.** Keep the original query and pair ranking as controls. Search for missing quantities, dates and entity links using only the question and first-pass context. Count every query-generation call and report answer accuracy, marked-message coverage, abstention, latency and regressions against both caps. Freeze the policy before applying it to a fresh cohort.

## Scope and verification

We verified the source checksum, question IDs, 50 history hashes, tokenizer and reader/judge settings against nine saved controls. All 100 new predictions and 100 judgments completed with DeepSeek Flash. These use KAI3's adapted LongMemEval rubric. The controls are earlier runs and the provider alias can change. Tests passed across all 36 offline checks. Production defaults are unchanged.

On this machine the shared local index averaged 29.03 seconds to build per history, with about 946 KB of vectors and 531 KB of rendered text before lexical and runtime overhead. Mean lookup plus packing took 48 ms and 63 ms. Reported answer times exclude index building, retrieval and judging. Each history is queried only once per cap here, so up-front indexing is significant. Store and reuse indexes in any latency-sensitive implementation.

[All 11 methods](leaderboard.csv) | [Group sizes](groups.csv) | [Paired tests](paired.csv) | [Evidence](evidence.csv) | [Efficiency](efficiency.csv) | [100 answers](questions.csv) | [Reproduction](../../../experiments/archive_memory/LONGMEMEVAL.md)
