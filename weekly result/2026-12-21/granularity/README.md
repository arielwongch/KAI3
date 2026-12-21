# A14 | Turn, pair and session retrieval

**Keep A12 as the control. Use turn retrieval as the simplest new challenger.** Mixing all three search units improved discovery on LoCoMo, but only one of nine newly complete candidate pools delivered all required evidence. Turn-only search matched the mixed method on both final totals. The only LongMemEval gain was long-13. No production defaults changed.

## Matched results

All 250 development questions ran. Final coverage counts questions containing every annotated message among 156 LoCoMo and 42 LongMemEval cases with eligible evidence. All methods use a 3,200-token context cap. Each question has exactly the same number of unseen candidate pairs across methods. The pool columns count cases where every missing message was available before selection, among the original 53 and 16 incomplete contexts.

| Candidate source | LoCoMo pool /53 | LoCoMo final /156 | LongMemEval pool /16 | LongMemEval final /42 |
|---|---:|---:|---:|---:|
| Original A12 | 14 | 106 | 15 | 30 |
| Pair ranking | 14 | 104 | 12 | 30 |
| Individual turns | 15 | 106 | 14 | 31 |
| Session-guided | 14 | 104 | 11 | 31 |
| Mixed | 17 | 106 | 14 | 31 |

Against A12, mixed retrieval gained two complete LoCoMo cases and lost two. It gained one LongMemEval case and lost none. Both exact paired p-values were 1.0. These small development comparisons do not establish a reliable improvement. Mixed and original both completed 19/63 and 11/19 multi-message cases. The earlier 6,000-token reference reached 114/156 and 36/42.

## What happened to the 39 incomplete LoCoMo pools?

- **Discovery.** Mixed retrieval supplied all missing clues in 9 of 39 previously incomplete pools, but lost 6 of the 14 originally complete pools. None of those six had been completed by A12 after packing. The wider, unmatched union of all five sources covered 27/53 before selection, averaging 77.6 candidates on these misses. That union was a diagnostic only.
- **Selection.** Of the nine newly complete pools, conv-44-2 reached the reader intact. Seven met the incoming size and pair-count limits but the selector skipped at least one needed pair. For example, conv-44-6 needed rank 3 while the selector chose ranks 2 and 1. Conv-44-0 required three pairs totaling 361 tokens, exceeding the two-pair limit. None of these nine failed solely through eviction.
- **Displacement.** Mixed retrieval also preserved conv-49-10, which A12 had broken. It lost conv-47-11 and conv-47-15 even though their evidence remained available. Overall it delivered 180/290 marked messages versus A12's 181.
- **Regression checks.** Mixed retrieval dropped required candidates from all three earlier two-pair LoCoMo cases. On LongMemEval it preserved long-19, long-23 and long-29. Long-28 was still present in the pool but unselected. All three new turn-based methods found long-13.

## Design and cost

A12's original pool combines lexical retrieval and adjacent pairs. Pair-only uses the frozen first-pass hybrid order beyond the existing context. Turn retrieval fuses BM25 on full dated messages with MiniLM cosine similarity, maps hits to containing pairs and deduplicates in rank order. Session retrieval fuses full-session BM25 with a normalized mean of turn embeddings, then takes one pair per ranked session per round in turn-relevance order. Mixed retrieval cycles through pair, turn and session lists and skips duplicates. All exclude pairs already in the 3,200-token context. The mean annotated pool sizes were 33.93 and 26.29 pairs.

The A12 cross-encoder scores full dated pairs using its original windowing. Each method independently ranks its pool. The same A12 objective selects zero to two pairs within 800 incoming tokens, protects covered query terms and recounts the chronological context. Maximum observed incoming and reader counts were 794 and 3,200. All 250 A12 context IDs and scores matched exactly. Reference labels entered only after selection.

| Added index work | LoCoMo | LongMemEval |
|---|---:|---:|
| Histories | 10 | 50 |
| Turns / sessions | 5,882 / 272 | 24,733 / 2,382 |
| Turns over 96-token dense preview | 79 (1.3%) | 13,083 (52.9%) |
| Turn + session vector payload | 9.01 MiB | 39.72 MiB |
| Total build time | 73.75 s | 544.58 s |
| Mean combined lookup | 27.44 ms | 37.50 ms |
| Extra unique pairs scored across arms | 8,260 | 1,368 |
| Extra cross-encoder time across arms | 377.51 s | 333.40 s |

The 96-token limit applies to the dense encoder, including question encoding. Keyword search uses full text. LongMemEval's high truncation rate limits conclusions about full-length semantic retrieval. Vector payload excludes lexical structures, source text and runtime overhead. Lookup excludes reranking and packing. CPU timings reflect concurrent local work and shared score reuse, so they cannot establish per-method production latency. All 103 offline tests passed. No external calls, answer generation or abstention evaluation occurred.

## A15 proposal

Freeze these pools and test whether preserving source information helps selection. Compare A12 rank alone with a modest bonus for candidates supported by multiple sources and a second slot reserved for a distinct source when it adds a new clue. Keep both budgets fixed. Track the nine newly complete pools, the two lost LoCoMo evidence sets, long-13 and the earlier lexical wins. Separately test full-window turn embeddings against the 96-token previews on long histories. Freeze a winner before evaluating fresh histories and answer accuracy.

## Reproduce

Run from the repository root with previous caches, datasets, tokenizer and both local checkpoints available.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/granularity_index.py
venv/Scripts/python.exe experiments/archive_memory/granularity_discovery.py
venv/Scripts/python.exe experiments/archive_memory/granularity_eval.py
venv/Scripts/python.exe experiments/archive_memory/granularity_trace.py
venv/Scripts/python.exe experiments/archive_memory/granularity_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Discovery](locomo-discovery.csv) · [Mixed-pool trace](mixed-trace.csv) · [Transitions](transitions.csv) · [Regression cases](trace.csv) · [Resources](resources.csv) · [Histories](histories.csv) · [All 1,250 rows](cases.csv) · [Index](../../../experiments/archive_memory/granularity_index.py) · [Evaluator](../../../experiments/archive_memory/granularity_eval.py)
