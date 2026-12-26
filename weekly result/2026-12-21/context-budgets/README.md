# A3 | How much context does paired retrieval need?

**Use 3,200 tokens as the efficiency baseline and 6,000 as the accuracy baseline for the next evaluation.** The larger cap scored highest, recovering 11 more answers across 200 questions while consuming 82% more answer API tokens. Increasing capacity helped, but the ranking still buried important evidence.

![Accuracy and evidence coverage curves](curve.svg)

## Fixed-budget results

| Context cap | Correct | Answerable | All citations found | Priority correct | Mean reader tokens | Mean answer API tokens | Mean answer time |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1,200 | 105/200 (52.5%) | 64/159 | 74/156 | 0/24 | 1,181 | 1,411 | 1.85 s |
| 3,200 | 131/200 (65.5%) | 91/159 | 103/156 | 7/24 | 3,167 | 3,424 | 1.96 s |
| 6,000 | 142/200 (71.0%) | 102/159 | 114/156 | 11/24 | 5,948 | 6,234 | 2.14 s |

The old paired run used variable caps averaging 3,200 tokens and scored 130/200. The new 3,200 cap is fixed for every question. Unrestricted history previously scored 153/200. These references are from the [A1 leaderboard](../leaderboard/README.md).

| Question type | 1,200 | 3,200 | 6,000 |
|---|---:|---:|---:|
| Multi-hop | 8/41 | 17/41 | 19/41 |
| Temporal | 22/41 | 30/41 | 33/41 |
| Open domain | 8/36 | 10/36 | 14/36 |
| Single-hop | 26/41 | 34/41 | 36/41 |
| Adversarial | 41/41 | 40/41 | 40/41 |

## What changed

- From 1,200 to 3,200, 29 answers improved and 3 regressed. Nine histories improved and one tied. The additional 402,678 answer tokens yielded 26 net correct answers, about 15,488 tokens per net gain.
- From 3,200 to 6,000, 16 improved and 5 regressed. Six histories improved, three tied and one declined. The extra 561,946 answer tokens cost about 51,086 per net gain. Just 3 of 16 wins coincided with newly complete citations. Supporting context beyond the cited turns, reader variation and judge variation can also matter.
- Of 63 questions with multiple cited turns, complete coverage rose from 8 to 18 to 25. Even the largest cap missed at least one cited turn for 38. Accuracy on those 63 went from 12 to 22 to 25. Correct answers do not always require all annotated IDs.
- The 24 [A2 priority cases](../paired-failures/README.md) were selected because paired retrieval previously missed a clue and full history answered correctly. At 6,000, 11 were fixed and 13 remained wrong. All 6 cases with complete citations were correct. Across the 18 with missing citations, the median last required pair ranked 159.5, versus 51 pairs delivered. This selected subset cannot estimate general accuracy.

## Measurement and caveats

We reproduced the earlier reader texts exactly on 200/200 questions. Each question used one frozen hybrid ranking of nonoverlapping same-session pairs. Packing chose whole pairs that fit and restored chronological order. A larger cap can change which units fit. We checked each cap and source order. No reference text, evidence IDs or review labels influenced selection.

All 600 cases are scored. There were 597 new answers, 598 judge requests including one retry, and 3 verified exact-context reuses at 1,200. API totals include reused measurements for like-for-like comparison and exclude judging, embedding and indexing. Reader API times exclude retrieval and judging. Mean local rank plus packing was 25, 33 and 44 ms, respectively. The same rank computation is attributed to each cap. No dollar estimates. One generation per condition and ten reused histories limit generalization. No production default changed.

## Next step

A4 should evaluate paired retrieval at both 3,200 and 6,000 on the existing LongMemEval cohort. Keep the same reader, judge and histories within that comparison. A5 can then test a second search pass inside 3,200 tokens against 6,000 single-pass retrieval. Measure multi-source coverage, overall paired changes and all extra model calls.

## Files and reproduction

[Group metrics](summary.csv) | [Question-level results](cases.csv) | [Wins and regressions](paired.csv) | [24 priority cases](priority.csv)

From the repository root, use the project environment and the saved archive inputs. The first command freezes rankings. The second is offline. The third uses the paid provider for missing results only. The final commands verify case identities and render the chart. The frozen plan lives at instance/archive_memory/pair_budgets.json.

```powershell
python experiments/archive_memory/pair_budgets.py
python experiments/archive_memory/compare_budgets.py
python experiments/archive_memory/pair_budgets.py --evaluate
python experiments/archive_memory/compare_budgets.py
python experiments/archive_memory/budget_chart.py
```
