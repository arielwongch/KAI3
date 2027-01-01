# A10 | Can a second dialogue pair complete missing evidence?

**Keep the current default. Test selecting both pairs together next.** Adding a complementary pair gained two complete LoCoMo cases and broke one relative to the single-pair control. Both gains needed only one new marked pair. The three cases that genuinely needed two feasible additions all failed because the fixed first choice occupied one of the two slots. LongMemEval retained all four earlier lexical recoveries but gained no new complete sets.

## Matched replay

All 250 development questions ran. A complete set contains every eligible annotated message. Multiple means two or more annotated messages, which may already be partly present. Each replacement policy used the same 3,200-token context cap and 800-token total incoming allowance.

| Method | LoCoMo /156 | Multiple /63 | LongMemEval /42 | Multiple /19 |
|---|---:|---:|---:|---:|
| Original pairs 3,200 | 103 | 18 | 26 | 8 |
| A9 router and A10 single | 104 | 18 | 29 | 11 |
| Add next feasible pair | 103 | 18 | 29 | 11 |
| Add complementary pair | **105** | 18 | **29** | 11 |
| Pairs 6,000 reference | 114 | 25 | 36 | 16 |

The complementary rule added a second pair on 142/156 annotated LoCoMo and 19/42 annotated LongMemEval questions. On LoCoMo it recovered conv-44-13 and conv-47-15 and broke conv-47-13 versus single (two-sided paired p = 1.0). Total marked turns rose from 177 to 179 of 290. On LongMemEval all three A10 policies kept 50/64 marked messages in aggregate and had identical complete-set outcomes. The prior recoveries long-19, long-23, long-28 and long-29 survived, as did the regression on long-18.

## Where selection failed

Of 53 incomplete LoCoMo baselines, 24 had no missing clue in the expanded pool and 15 had only some. The other 14 could be completed by directly packing the required additions under the same eviction rule. Eleven needed one pair and three needed two. The complementary policy rescued four of the eleven and none of the three. Ranks below are one-based positions in the expanded fusion order.

| Case | Required pair ranks | A9 first choice | Complementary selection |
|---|---|---:|---|
| conv-26-0 | 3, 7 | 10 | 10 |
| conv-30-7 | 8, 30 | 3 | 3, 1 |
| conv-50-3 | 2, 5 | 13 | 13, 1 |

Among 16 incomplete LongMemEval baselines, one lacked evidence in the pool, four exceeded the incoming budget and three lost a required existing clue when directly packing the missing pairs. Eight could be completed with one pair. The router recovered four. These diagnostics use labels after selection and test the required pairs alone under the implemented eviction rule. They do not establish a global optimum over all possible evictions.

## Design and validation

Merge up to 24 unseen lexical pairs with neighbors up to two pairs away from each of five high-ranked original pairs within the same session. Deduplicate and use reciprocal rank fusion. Keep the A9 first choice when feasible. The simple control adds the first other fitting pair. The complementary rule scores two points per additional question term and one for a different session. It requires question overlap and either a new question term or a different session with at least two shared question terms and additional vocabulary. Session changes are only a proxy for distinct events. Skip the second addition if no candidate qualifies.

Protect the top original pair and covered question terms, remove lower-ranked pairs as needed and recount the chronological text. The complementary arm peaked at 797 incoming and 3,200 final tokens. All 250 single contexts matched A9 message IDs. The audit checked 750 A9 control rows and all 53 LoCoMo discovery counts. All 74 offline tests passed. The combined three-arm replay averaged 113 ms on LoCoMo and 259 ms on LongMemEval, excluding the cached A9 decision and post-hoc diagnostics. No external calls or production changes. Answer accuracy and abstention remain unmeasured.

## A11 proposal

Compare the fixed first choice with joint selection of zero, one or two whole pairs. Keep the expanded pool and budgets constant. Score sets for query coverage, complementary terms and cost of displacing existing evidence. Include an unchanged option. Inspect the three two-pair cases, the four prior lexical wins and regressions across the full cohort. Freeze before testing fresh histories. A separate discovery experiment is still needed for the 39 LoCoMo misses with incomplete candidate pools.

## Reproduce

From the repository root with previous benchmark caches, local tokenizer and datasets installed, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe -m experiments.evidence_selection.MultiEvidence
venv/Scripts/python.exe -m experiments.evidence_selection.MultiAudit
venv/Scripts/python.exe -m experiments.evidence_selection.MultiTrace
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Paired tests](paired.csv) · [Feasibility](opportunities.csv) · [Changed evidence counts](changes.csv) · [Two-pair trace](two-pair-trace.csv) · [All cases](cases.csv) · [Implementation](../../../experiments/evidence_selection/MultiEvidence.py)
