# A8 | Can semantic reranking improve the second search?

**Keep the existing paired retriever.** Semantic ranking matched adjacent dialogue on LoCoMo, cost more to compute in this replay and lost all four previous lexical recoveries on LongMemEval. The next test should preserve strong lexical candidates when combining sources.

## Complete evidence sets

All 250 development questions ran. Scores count questions containing every annotated message, excluding cases without eligible evidence. Parentheses give wins and losses relative to the 3,200 baseline.

| Order | LoCoMo /156 | LongMemEval /42 |
|---|---:|---:|
| Pairs 3,200 | 103 | 26 |
| Original lexical | 103 (+1/−1) | **29 (+4/−1)** |
| Original adjacent | **105 (+3/−1)** | 25 (+0/−1) |
| Reciprocal rank fusion | 103 (+1/−1) | 27 (+2/−1) |
| Semantic order on the same eight as fusion | 104 (+2/−1) | 25 (+0/−1) |
| Semantic order on the full union | **105 (+3/−1)** | 25 (+0/−1) |
| Pairs 6,000 reference | 114 | 36 |

## Where the evidence went

**LoCoMo.** Only 19 of 53 incomplete cases had any missing cited message in the combined pool. With the same eight candidates as fusion, semantic ranking put useful evidence first in six cases versus two. Ranking the full pool reduced shortlist hits from 16 to 13 but completed three sets versus one for fusion. Against adjacent dialogue it gained two and lost two. Multi-message coverage rose from 18/63 at baseline to 19/63.

**LongMemEval.** The pool contained a missing clue for 14 of 16 incomplete cases. Lexical search ranked a useful pair first in eight cases, fusion in four and semantic ranking in two. After feasibility and eviction checks the respective complete recoveries were four, two and zero. The decline was already present with identical shortlist membership. The semantic and lexical outcomes differed on four questions, all favoring lexical search (two-sided paired p = 0.125). These small, exploratory development comparisons do not establish general superiority.

| Previous lexical recovery | Lexical rank | Fusion rank | Semantic rank in full-pool top eight |
|---|---:|---:|---:|
| long-19 | 1 | 1 | 5 |
| long-23 | 1 | 4 | 7 |
| long-28 | 1 | 4 | 8 |
| long-29 | 1 | 1 | Outside |

All four candidates were feasible. Three stayed available but ranked too low for first-feasible selection. One left the shortlist. The data show that cosine similarity demoted the needed evidence. They do not identify which linguistic features caused it.

## Method and cost

Use A7's first eight unseen lexical and adjacent pairs per source. Deduplicate by pair ID. Sum reciprocal ranks with offset 60 and lexical-first tie order. Score candidate text with dates and without archive IDs using local all-MiniLM-L6-v2, taking the highest question cosine across overlapping chunks. Break semantic ties by fusion order. Compare reordering fusion's top eight with choosing eight from the union of up to 16. All arms use the same A7 first-feasible policy, admitting one pair costing at most 800 tokens while preserving the first pair and covered question terms. Replayed all 500 original source contexts exactly. Semantic contexts peaked at 3,200 tokens.

After model warmup, on-demand chunking and embedding of the union plus scoring averaged 410 ms per LoCoMo question and 1,583 ms on LongMemEval. These timings exclude first retrieval and packing. Reusing stored candidate embeddings could reduce this overhead. The tokenizer warned during length checking. The existing chunker shortens overlength decoded chunks before embedding. All 60 tests passed. No external calls or production changes. Evidence coverage alone cannot establish answer accuracy, abstention or end-to-end latency.

## A9 proposal

Freeze candidate lists and compare lexical-first, fusion, and a rule that keeps the first feasible lexical pair when it uniquely matches a question number, date or named phrase. Otherwise use semantic order. Track all prior lexical recoveries, regressions and first-choice hits separately. For LoCoMo, evaluate broader discovery separately because 34 of 53 misses had no useful candidate in either list. Validate a frozen winner on fresh histories before reader testing.

## Reproduce

Run with A3–A7 caches, local model weights and datasets present.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe -m experiments.retrieval.SemanticRetrieval
venv/Scripts/python.exe -m experiments.retrieval.SemanticAudit
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Selection diagnostics](selection.csv) · [Paired tests](paired.csv) · [All cases](cases.csv) · [Implementation](../../../experiments/retrieval/SemanticRetrieval.py). Detailed rankings and scores are cached in instance/semantic.
