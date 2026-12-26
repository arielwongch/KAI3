# A19 | Can keyword coverage protect evidence?

**Do not advance these selectors to paid evaluation.** On the 42 answerable A17 LongMemEval S development questions, none beat both compact controls on complete sets or matched their low eviction counts. A18's two-message ceiling of 38 remains out of reach for these rules.

| Method | Complete /42 | Marks /70 | Sets gained / lost vs pairs | Prior marks evicted | Mean reader tokens |
|---|---:|---:|---:|---:|---:|
| Original pairs | 29 | 48 | 0 / 0 | 0 | 2,915 |
| A17 reranked pairs + keyword message | 31 | 54 | 2 / 0 | 2 | 2,736 |
| A17 learned message | 31 | 52 | 2 / 0 | 3 | 2,753 |
| Keyword | 28 | 46 | 1 / 2 | 6 | 2,706 |
| Keyword + keep original source | 29 | 47 | 1 / 1 | 5 | 2,707 |
| Coverage | 29 | 45 | 1 / 1 | 5 | 2,696 |
| Coverage + keep original source | 29 | 45 | 1 / 1 | 5 | 2,703 |

## What changed

- **Retention helped once.** Keeping an original source changed three keyword contexts. It saved the painting preference (6b7dfb22). With coverage it changed two contexts and recovered no additional marks.
- **New words were a weak signal.** With strict retention, the coverage bonus changed 11 contexts. It recovered two new marks versus four for keyword selection, missing a bike preference (1d4e3b97) and a competitive sports clue (ef66a6e5) that keyword selection included. Neither question had complete evidence under either method.
- **A word can survive while a fact disappears.** All four methods completed the BBQ sauce update (18bc8abd) but broke the gift total (a3332713). Computing the total needs both marked messages. Even strict retention preserved every matched query term in original messages while losing one of those two marks.
- None of the eight A17 learned-reader errors gained a complete set. These are evidence measurements only. No reader, judge or production changes were made.

## Experiment

All four new arms start from the same cached paired context and mixed candidate pool. Choose greedily from messages with positive keyword overlap, with one message per pair, at most two messages, 800 incoming tokens including separators and 3,200 tokens for both raw and reader contexts. Keyword counts distinct matched query terms. Coverage adds one point per term absent from the starting context and earlier selections. Ties follow pool and message order.

The A17 packer already preserves matched terms if an incoming message can supply them. Standard eviction follows that rule. Strict eviction requires every original matched term to remain in a prior pair. Keep the top pair and remove lower-ranked pairs first. A17 cached chronological IDs without fusion ranks or reranker scores. All four new arms rank original pairs by overlap, breaking ties chronologically. The historical A17 controls include learned pair ranking. Only comparisons within the new four arms isolate the two rule changes.

Mean selection time was 125–130 ms from cached pools. Historical lookup includes retrieval and reranking, so these times cannot establish an end-to-end speedup. The new methods averaged 627–631 incoming tokens versus 399 for A17 overlap. Larger additions plausibly increase eviction pressure. This comparison cannot isolate the effect of size.

## A20

Test candidate discovery separately before changing packing again. Keep the original A17 pool as a prefix. Append up to eight unique lexical and same-session neighbor pairs each, then compare against the same number of extra fusion-ranked pairs. Measure additional marks discovered and the two-slot oracle at 800 incoming and 3,200 total tokens on all 42 cases. Audit 06f04340, d6233ab6 and a3838d2b individually. The last needs three missing messages even with perfect retention, so count partial gains separately. Cache ranks and scores for later controlled replay. Require an increase in complete sets before spending on reader validation.

## Reproduce

Run from the repository root with the local A17 caches. All 132 offline tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/source_retention.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [294 question and method rows](cases.csv) · [Implementation](../../../experiments/archive_memory/source_retention.py) · [Tests](../../../tests/test_source_retention.py) · [A18](../README.md)
