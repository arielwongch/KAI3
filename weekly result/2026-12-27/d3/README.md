# D3 | Can a cheap decision predict when to search?

27 December 2026 · 486 inputs · 1,944 replayed choices

**Use the automatic second search as the LongMemEval control.** A small learned classifier achieved the same 29/36 complete contexts on the new C3 questions, up from 25/36 on a single pass. It searched 35 times out of 36. We required at most 27 searches, no loss against either lookup control and no regression relative to the initial ranking. The cost target failed.

## Fixed-budget evidence coverage

Each cell gives complete evidence sets, followed by the number of second searches in parentheses. Calls include unannotated inputs, so their denominator is the full input count. The last column is a label-aware upper bound for choosing between the two outputs.

| Cohort | Annotated / inputs | Single | Always | D1 rule | Learned | Hindsight |
|---|---:|---:|---:|---:|---:|---:|
| Original LoCoMo | 156/200 | 103 (0) | 102 (200) | 104 (124) | 104 (101) | 106 |
| C2 LoCoMo | 163/200 | 122 (0) | 123 (200) | 122 (102) | 123 (81) | 124 |
| Original LongMemEval S | 42/50 | 26 (0) | 30 (50) | 29 (40) | 30 (43) | 30 |
| C3 LongMemEval S | 36/36 | 25 (0) | 29 (36) | 28 (26) | 29 (35) | 29 |

The classifier matched the always-search total on C2 with 119 fewer lookups. It avoided the one harmful search but missed one of the two gains. On original LoCoMo, both selective policies gained three completions and lost two. No single policy dominated across collections.

## Why the transfer gate failed

- **Missing evidence was common enough to matter.** Twelve of the 36 C3 first pages were incomplete. Continuing the original ranking completed one. Searching completed five. The other seven stayed incomplete. The classifier flagged all 12 incomplete pages and 23 of 24 complete pages. Its ROC AUC was 0.646. The fixed threshold transferred poorly.
- **The useful action was specific.** All four net gains were temporal questions, from 4/12 to 8/12. User recall stayed 11/12 and updates stayed 10/12. D1 missed the extra gain on `a3045048` because all retained query terms already appeared on the first page. Only one of the two required turns was present. C3's one repeated marked message was in another case, `3b6f954b`.
- **Compute savings were negligible.** On C3 the gate cost about 1.46 ms per question, plus an estimated 61.63 ms for the searches it chose. Always searching averaged 63.32 ms. The small difference is within plausible timing variation. D1 spent about 46.17 ms per question on searches and completed one fewer case.
- **The estimate is uncertain.** Four paired wins, no losses and 32 ties give a two-sided exact p-value of 0.125. A future test should compare the incremental benefit of lexical lookup with widening the context, especially on date questions, using unused histories and graded answers. The observed subgroup is exploratory.

## Exploratory answer replay

We also used the same decisions to choose between **3,200 and 6,000 tokens** using historical [A3](../../2026-12-21/context-budgets/README.md) and [A4](../../2026-12-21/longmemeval/README.md) answers and grades. This is a second action with a different budget. It tests whether routing to a larger context would have selected better existing answers. No new answers were generated, and no such grades are available on C3. The gate can operate on the first page of the smaller retrieval before selecting the final budget.

| Cohort | Policy | Wide contexts | Correct | Wins / losses vs 3,200 | Answer API tokens |
|---|---|---:|---:|---:|---:|
| LoCoMo | Fixed 3,200 | 0 | 131/200 | — | 684,829 |
| | Fixed 6,000 | 200 | 142/200 | 16 / 5 | 1,246,775 |
| | Missing-word rule | 124 | 141/200 | 12 / 2 | 1,033,056 |
| | Learned | 101 | 139/200 | 10 / 2 | 966,933 |
| LongMemEval | Fixed 3,200 | 0 | 42/50 | — | 176,765 |
| | Fixed 6,000 | 50 | 45/50 | 5 / 2 | 316,954 |
| | Missing-word rule | 40 | 44/50 | 4 / 2 | 289,523 |
| | Learned | 43 | 45/50 | 5 / 2 | 297,301 |

On LoCoMo, the deterministic rule spent 17.1% fewer answer tokens than always widening and missed one additional answer. The learned policy saved 22.4% and missed three more. The cost totals are answer-request input plus output, excluding judging and local routing.

How much of this performance comes from simply spending more? Under uniformly random allocation of exactly 124 wide contexts on LoCoMo, the expected score was 137.82/200. About 11% of such allocations scored at least 141. At 101 wide contexts the expected score was 136.56 and about 20% reached 139. On LongMemEval the learned policy's 45 matched the full wide score, but 56% of random allocations of 43 wide contexts also reached 45. The exact allocation calculation conditions on these fixed outcomes and call counts. It does not control exact token expenditure or establish generalization.

[Budget outcomes](budget-cases.csv) · [Allocation comparison](budget-summary.csv) · [Replay code](../../../experiments/archive_memory/d3_budget.py)

## Reproduction and scope

Follow [the frozen protocol](protocol.md). For each visible page we compute six inexpensive features based on content-word coverage, repetition, query length and number of turns. A class-balanced logistic regression predicts whether any annotated turn is missing. A score of at least 0.5 requests a second search. The D1 rule checks for any missing question term. The alternative actions are to continue with the existing ranking or run one lexical search with the original question. Both preserve the visible prefix. We reconstruct turn boundaries using source messages so a paragraph break cannot create a fake turn.

We train on the 156 annotated original LoCoMo questions. Each LoCoMo prediction excludes its entire conversation from training. We apply the full LoCoMo model to LongMemEval without refitting. The original and C2 cohorts were studied in earlier rounds. [C3](../c3/README.md) is the new transfer evaluation. Its answer sessions are disjoint by identifier and normalized session text under C3's exclusions. Distractors overlap. Questions without usable marks count toward compute but not evidence metrics.

Timing covers feature extraction and prediction at batch size one, excluding training, tokenization for constructing the page, initial ranking, packing and final generation. Lookup overhead is estimated from the cached search measurements on the cases actually selected. The rule's own string processing is not timed. Workstation load varied. All scores concern annotated evidence except for the explicitly separate historical grade replay.

Run after D1, D2, C2 and C3, with their local artifacts, caches, and tokenizer. The D2 reader itself does not run in D3.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/d3_inputs.py
venv/Scripts/python.exe experiments/archive_memory/d3_inputs.py --transfer
venv/Scripts/python.exe experiments/archive_memory/d3_lookup.py
venv/Scripts/python.exe experiments/archive_memory/d3_budget.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d3_lookup
~~~

[Summary](summary.csv) · [All decisions](cases.csv) · [Features and controls](../../../experiments/archive_memory/d3_inputs.py) · [Training and scoring](../../../experiments/archive_memory/d3_lookup.py)
