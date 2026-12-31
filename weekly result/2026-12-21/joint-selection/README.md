# A11 | Joint evidence selection

**Keep A10 as the experimental comparison and leave production unchanged.** Joint selection preserved all four earlier LongMemEval recoveries. It gained one complete LoCoMo case and lost two against A10. None of the three feasible two-pair opportunities were recovered. The scoring rule ranked all three too low even after removing its preference for the previous first choice.

## Matched results

All 250 development questions ran. Coverage counts questions with every annotated message present. Multiple means at least two marked messages. The larger reference is the only method above the 3,200-token reader cap.

| Policy | LoCoMo /156 | Multiple /63 | LongMemEval /42 | Multiple /19 |
|---|---:|---:|---:|---:|
| Original 3,200 | 103 | 18 | 26 | 8 |
| A10 complementary | 105 | 18 | 29 | 11 |
| Joint selection | 104 | 18 | 29 | 11 |
| Original 6,000 | 114 | 25 | 36 | 16 |

| Scoring control | LoCoMo /156 | LongMemEval /42 |
|---|---:|---:|
| Require previous lead for any swap | 104 | 29 |
| Allow at most one incoming pair | 102 | 29 |
| Remove eviction penalty | 103 | 28 |

- **More individual clues did not translate into more complete sets.** Joint selection retained 180 of 290 LoCoMo marks versus A10's 179. It completed conv-49-6 but lost conv-30-1 and conv-49-7. The paired two-sided p-value was 1.0. Removing the hard lead constraint traded two wins for two losses against the locked control.
- **Eviction cost helped slightly.** Including it recovered one additional complete case per dataset with no losses against the unpenalized control. It preserved long-19 alongside long-23, long-28 and long-29. The four wins and one loss versus original LongMemEval retrieval were all on multi-message cases.
- **The unchanged option was rarely competitive.** Joint selection added two pairs on 148/156 annotated LoCoMo cases and 29/42 LongMemEval cases. It kept the context unchanged on zero and one respectively. This scoring rule still favors replacement.

## Why the three combinations lost

All three required combinations fit the budget. Their ranks below are among nonempty sets within the incoming allowance before applying eviction penalties. The last column removes the 1.5-point lead preference in a post-hoc score check.

| Case | Question terms matched by required set | By selected set | Required rank | Without lead bonus |
|---|---:|---:|---:|---:|
| conv-26-0 | 1/5 | 1/5 | 247/741 | 221 |
| conv-30-7 | 3/5 | 4/5 | 76/595 | 49 |
| conv-50-3 | 0/2 | 2/2 | 758/820 | 758 |

None of the required sets introduced a previously absent question term. Two scored below the unchanged option even before eviction costs. The third had a positive score but lost to a set with more lexical overlap. This points to a weakness in using repeated question words as a proxy for answer support. These three examples are exploratory.

## Implementation and verification

Reuse the exact A10 candidate pools. Enumerate every single and unordered pair of additions costing at most 800 tokens combined. The empty set scores zero. Award one point per distinct matched question term, another for each previously uncovered term, 1.5 for retaining the routed lead and 1/(1 + zero-based rank/5) per incoming pair. Subtract one per addition plus incoming tokens divided by 800. Give pairs one extra point if both contribute distinct question terms and half a point for different sessions when both match. Subtract the same rank weight for each displaced original pair. These weights are experimental choices.

Reuse A10's chronological packing, top-pair and question-term protections, and final token recount. Stop evaluating lower-scoring sets when the best possible remaining score cannot beat the incumbent. A regression test compares this pruning with a full scan. Across the cohort, scoring averaged 492 size-eligible sets per question. Running all four A11 arms together took an average 194 ms per question with cached pools. Joint selection peaked at 797 incoming and 3,200 final tokens.

All 81 offline tests passed. The audit checked 1,000 prior control rows. No external calls or production changes. This measures annotated evidence coverage only. Reader accuracy, abstention and end-to-end cost remain untested.

## A12 proposal

Test a local question–passage cross-encoder on the frozen candidate pool before changing packing again. Compare lexical scoring, cross-encoder scoring and a blend on identical candidates. Track the rank of missing evidence and complete-set gains and losses separately. Check the three missed combinations and four lexical wins, then validate a frozen policy on fresh histories. Separately, A10 found incomplete candidate pools for 39 of 53 LoCoMo misses, which reranking alone cannot solve.

## Reproduction

Run from the repository root with the previous local caches, datasets and tokenizer available.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe -m experiments.evidence_selection.JointSelection
venv/Scripts/python.exe -m experiments.evidence_selection.JointAudit
venv/Scripts/python.exe -m experiments.evidence_selection.JointBreakdown
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Paired comparisons](paired.csv) · [Seven regression cases](trace.csv) · [Score breakdown](breakdown.csv) · [Changed counts](changes.csv) · [All cases](cases.csv) · [Implementation](../../../experiments/evidence_selection/JointSelection.py)
