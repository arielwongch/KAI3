# A22 | Which retrieval decision loses the clue?

**Improve pair ranking first.** Every one of the six recoverable incomplete sets needed a pair outside A17's chosen two. Three also needed a different message from the one the keyword rule would select. Changing messages inside the original pair choices recovered zero additional marks.

## Evidence ceilings on 42 answerable LongMemEval S development questions

| Pair choices | Message choice | Complete /42 | Marks /70 |
|---|---|---:|---:|
| Fixed A17 | Fixed A17 keyword | 32 | 56 |
| Fixed A17 | Best member | 32 | 56 |
| Best in frozen pool | A17 keyword | 35 | 60 |
| Best in frozen pool | Best member | 38 | 64 |

All four rows assume perfect retention of marked prior evidence. The deployed-style A17 keyword experiment achieved 31/42 before this relaxation. The 32 baseline matches [A21](../fixed-eviction/README.md) and the 38 joint ceiling matches [A18](../README.md) question by question.

## Six recoverable gaps

The ranks below are one-based positions of the missing evidence pair in the original pool, sorted by the A17 cross-encoder score before joint packing. The last column uses the existing [A17 overlap grades](../../2026-12-21/answer-transfer/questions.csv).

| Question | Type | Changes needed | Pair rank | A17 answer passed |
|---|---|---|---:|---|
| 75832dbd | Preference | Pair | 20 | Yes |
| 1c0ddc50 | Preference | Pair | 12 | Yes |
| gpt4_8279ba03 | Temporal | Pair | 15 | No |
| 0edc2aef | Preference | Pair and member | 17 | No |
| 1d4e3b97 | Preference | Pair and member | 8 | Yes |
| 2c63a862 | Temporal | Pair and member | 9 | Yes |

A reranker limited to the current top five would miss all six. Four answers already passed, so gains in annotation coverage may have little effect on measured accuracy. Two preference cases still lack evidence in the pool (06f04340 and d6233ab6). Two questions need more than two additions (gpt4_15e38248 and a3838d2b), with a3838d2b also missing a clue from the pool.

## Method and checks

Replayed all 42 A17 keyword contexts with verified scores, IDs, additions and reader text. After replay, annotations identify the largest feasible set of missing clues under two distinct pairs, one message per pair, 800 incoming tokens and 3,200 total tokens. The fixed row keeps both actual additions. Other rows allow skipping, so unmarked additions can be omitted without reducing the maximum. Ties favor lower incoming cost. Every maximum has a chronological packing witness retaining original marked pairs and relaxing rank and term guards. All 168 witnesses fit both raw and reader budgets. No new grading, paid calls or production changes.

## A23 | Test message scores as a pair-ranking signal

Score each message in the full frozen pool independently with the local cross-encoder. Rank a pair by its better message and compare against whole-pair scores and reciprocal rank fusion of the two rankings. Initially freeze the keyword member rule, joint optimizer and ordinary eviction. Then cross the rankings with choosing the higher-scoring member. A17's learned member arm provides a control. Measure missing-clue recall at ranks two and five, complete sets gained and lost, prior marks evicted and incremental scoring time. Require a net gain over 31/42 without losing more than two prior marks before considering fresh reader evaluation.

## Reproduce

Run from the repository root with local caches and model weights. All 144 offline tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/pair_attribution.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Per question](cases.csv) · [22 missing clues](missing.csv) · [Packing witnesses](witnesses.csv) · [Implementation](../../../experiments/archive_memory/pair_attribution.py) · [Tests](../../../tests/test_pair_attribution.py)

Pair indices and message positions are zero-based. A blank rank indicates a clue outside the pool. The keyword match flag records whether the pool's keyword selector would supply that specific message.
