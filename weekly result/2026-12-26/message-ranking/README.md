# A23 | Does scoring individual messages improve pair ranking?

**Keep whole-pair ranking with keyword message selection as the compact reference.** It retained 54 of 70 annotated messages and completed 31 of 42 evidence sets. No challenger completed an additional set. A22 required more than 31 complete sets and at most two prior marks lost before fresh reader validation.

## Results

All six methods used the same 42 answerable LongMemEval S development histories. Top two and top five count missing clues whose pair reached that rank before packing. The original context lacked 22 clues, 18 of which were available in the frozen pools. Evicted counts marked messages lost from the starting context.

| Pair ranking | Member rule | Top 2 /22 | Top 5 /22 | Recovered | Evicted | Marks /70 | Complete /42 |
|---|---|---:|---:|---:|---:|---:|---:|
| Whole pair | Keyword | 8 | 9 | 8 | 2 | 54 | 31 |
| Whole pair | Learned | 8 | 9 | 7 | 3 | 52 | 31 |
| Maximum member score | Keyword | 6 | 10 | 6 | 3 | 51 | 31 |
| Maximum member score | Learned | 6 | 10 | 7 | 4 | 51 | 30 |
| Reciprocal rank fusion | Keyword | 6 | 9 | 7 | 2 | 53 | 31 |
| Reciprocal rank fusion | Learned | 6 | 9 | 7 | 3 | 52 | 31 |

## Why the top-five improvement did not carry through

- On preference question 1c0ddc50, the maximum score moved the missing pair from rank 12 to 3. All six methods still missed the clue. None of the six pairs needed to close A22's gaps reached the top two under any ranking.
- On temporal questions 2c63a862 and a3838d2b, both alternatives moved a relevant pair from second to third. The optimizer considers the full pool, so raw rank is a signal rather than a hard cutoff.
- Whenever a chosen pair contained a missing annotated message, the member selector recovered it. The failure on this sample is upstream of member choice for those selected pairs. This does not imply both member rules would work on different pairs.
- Maximum scoring with learned selection lost a previously complete case (7a87bd0c) by evicting a prior clue. Fusion changed 20 keyword contexts and 17 learned contexts without changing which questions had complete evidence.

## Cost and controls

Both whole-pair controls exactly reproduced the 84 A17 contexts. The local pinned cross-encoder scored 1,161 candidates. Whole-pair scoring averaged 4.19 seconds per query on CPU. The separate message pass for two-member pairs averaged 4.39 seconds. Seven singleton pairs reused their whole score because the model input is identical. The two passes together averaged 8.58 seconds. Fusion needs both. Maximum ranking can reuse the learned member scores. A standalone maximum-only pass including singletons was not timed. Order alternated by case after warmup. These are single-run scoring times, excluding retrieval, packing, reading and grading.

The experiment used reciprocal ranks with a constant of 60, one-based ranks and stable pool order for ties. A17's joint optimizer, ordinary eviction, two incoming slots, 800 incoming tokens and 3,200 raw and reader token limits stayed fixed. Annotations were used only after context selection. These are evidence measurements on development data. No paid calls, answer regrading or production changes.

## A24 proposal

Test whether the scorer favors a helpful assistant reply over the user's own statement. Compare user-message scores against whole-pair and maximum scores across the full frozen pool, keeping keyword selection fixed first. Fall back to the whole score when no user message exists. Use message roles only, without question-type labels. Report changes by speaker and on preference, temporal and other questions separately. Track rank gains and lost complete sets alongside eviction. Advance only above 31 complete sets with at most two evicted marks. If that fails, move to a different relevance model or query representation before further score fusion.

## Reproduce

Use the A17, A20 and A21 caches plus the pinned local model. The first command builds the A23 cache once. Subsequent runs reuse scores and recorded timings. All 149 offline tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/score_ranking.py
venv/Scripts/python.exe experiments/archive_memory/message_ranking.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [252 contexts](cases.csv) · [Clue ranks](clues.csv) · [CPU timings](timing.csv) · [Scoring](../../../experiments/archive_memory/score_ranking.py) · [Comparison](../../../experiments/archive_memory/message_ranking.py) · [Tests](../../../tests/test_message_ranking.py)

In the clue table, position and pair_index are zero-based. The pair, maximum and fusion columns are one-based ranks. Blank ranks mean the clue was outside the pool.
