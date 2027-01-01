# Saved compaction audit | 31 December 2026

**Keep the current controls.** All 25 portable exports reproduce the [November inventory](../../../reports/saved-run-audit-2026-11-18.md) scores. All 1,200 final question records across nine compaction runs link to complete histories and have judgments. Zero remain blocked. No model calls, fresh comparisons or changes to application settings were made.

## Final size and rewrite cost

The [December diagnostic](../../2026-12-20/README.md) used 200 questions on ten histories. Matching dataset hash and question keys against full context gives a baseline of 1,159,573 UTF-8 bytes, counting each supplied history once. Reader size includes formatting. Stored size uses the final storage counter. Rewrite percentages divide summed output tokens by summed input tokens over committed operations in reader-linked ingestions, so intermediate text may count repeatedly.

| December condition | Correct | Stored bytes | Reader bytes | Share of full | Rewrite ratio | Recorded write tokens | Unknown usage / requests |
|---|---:|---:|---:|---:|---:|---:|---:|
| One-shot | 85 | 68,920 | 68,920 | 5.94% | 4.33% | 413,216 | 2/12 |
| Repeated | 81 | 119,169 | 120,023 | 10.35% | 12.08% | 532,287 | 1/56 |
| Dated | 78 | 117,674 | 118,414 | 10.21% | 15.16% | 717,668 | 0/57 |

Dated supplied 1,609 fewer bytes than repeated despite its larger rewrite ratio. Both plain conditions used the same recent_b prompt. These saved results cannot isolate its effect.

## Historical prefix and recovery

The historical cohort has a different dataset hash. Each run has 100 questions. Per-conversation source hashes agree across all nine runs. The 25 exports include 23 with 100 binary judgments and two reranker exports with 99. The November report records judge-only recovery separately. Export matching checks the recorded scores and case counts only.

| Historical label | Correct | Reader bytes | Rewrite ratio | Incomplete / ingestions | Recorded write tokens | Unknown usage / requests |
|---|---:|---:|---:|---:|---:|---:|
| 25% one-shot | 55 | 116,667 | 8.61% | 1/11 | 419,734 | 12/22 |
| 25% repeated | 36 | 154,891 | 20.35% | 5/15 | 2,321,092 | 5/163 |
| 50% one-shot | 61 | 160,325 | 11.85% | 4/16 | 493,835 | 9/20 |
| 50% repeated | 51 | 193,838 | 34.43% | 5/15 | 2,262,493 | 18/168 |
| 75% one-shot | 51 | 136,281 | 10.15% | 4/14 | 436,062 | 26/36 |
| 75% repeated | 46 | 194,725 | mixed tokenizers | 25/35 | 4,791,435 | 27/367 |

- The 44 incomplete ingestions include 19 over-budget endings, nine incomplete responses, five unspecified invalid endings, four connection errors and two cancellations. Five had no failed rewrite event, including two file replacement errors and three without a recorded cause. Incomplete responses alone do not establish transport failure. This analysis excludes separate fact extraction runs.
- The 75% repeated run combines five histories without recorded policy, three under measured-budget v2 and two under stable-goal v6. Keep it separate from controlled comparisons. For 50% one-shot, frozen reuse split conv-26 and conv-30 across two IDs each. Matching source, exact reader digest and stored byte counts allow each history to count once.
- Costs cover all recorded ingestions including failed work. Four token totals and seven request lists were absent across the historical runs. Unknown usage counts only listed requests lacking confirmed complete usage. Treat recorded sums as partial wherever coverage is incomplete.

## Source spot check

In the December conv-26 inputs, Caroline attended a parade the week before July 3 (D5:1), missed another (D10:7), then attended one around August 11 (D11:4). Repeated retained the August event only. Its answer to question index 4 therefore has source support despite missing the reference date. The broad summer question permits multiple answers. Neither one-shot nor dated preserved the parade sequence.

Repeated preserved the birthday concert but lost the relative date from D11:1, reported August 14 about the previous night. Repeated and dated retained the precautionary nature of the café sign (D16:16–18). The dated note cites D16:16 alone even though D16:18 supplies that qualification. These are targeted observations on one history. Fresh natural histories with completed events and abstentions are still needed to compare prompts.

## Replay

From the repository root, run `python -B -m experiments.evaluation.CompactionAudit` and `python -B -m unittest discover -s tests -p test_compaction7.py`. Four tests passed. The script reads local result headers before bulky recordings and uses saved benchmark snapshots for historical build details. [Exports](exports.csv), [builds](builds.csv) and [runs](runs.csv) preserve run and source identifiers, per-ingestion evidence and aggregate denominators.
