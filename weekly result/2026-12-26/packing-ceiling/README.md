# A48 | How much can packing alone recover?

26 December 2026 · LongMemEval S · Offline analysis of [A47 mixed ranking](../soft-shortlist/README.md)

**Only four of 19 incomplete multi-session contexts can be completed with the existing eight candidates.** Perfect selection could raise complete evidence coverage from 45/64 to 49/64. Keeping the same eviction decision limits the gain to two. Reaching 48/64 would require at least one joint change as well as preserving enough existing successes.

## What can change

| Input group | Complete | Maximum | Recoverable cases |
|---|---:|---:|---|
| Multi-session | 45/64 | 49/64 | Two incoming, two joint |
| Temporal | 18/20 | 18/20 | None |
| Knowledge updates | 20/20 | 20/20 | Already complete |
| Ordinary assistant | 29/30 | 30/30 | One eviction |
| Displaced evidence | 26/30 | 26/30 | None |
| Earlier rewrites | 6/6 | 6/6 | Already complete |
| Indirect ordinary | 12/12 | 12/12 | Already complete |
| Indirect displacement | 10/12 | 10/12 | None |
| Indirect personal | 8/12 | 9/12 | One incoming |

The groups overlap. The displacement rows count complete contexts across all histories. A47’s 18/21 counted individual missing assistant messages. A48 measures the best possible retention of marked messages using annotations. It does not predict answer accuracy or give the selector access to those labels at runtime.

## Why the 19 multi-session contexts failed

- **Two incoming choices.** In `a08a253f` and `bc149d6b`, the missing messages cost 101 and 114 tokens respectively. Both can fit if the packer swaps one incoming message while keeping the original eviction.
- **Two avoidable losses.** In `d6062bb9` and `gpt4_d12ceb0e`, the starting context already contained every mark. Keeping all three additions forces an eviction that loses evidence. Changing the additions and the eviction together can restore completeness. Skipping replacement also works here.
- **Fifteen beyond the current packer's reach.** Nine lacked at least one mark in the candidate pool. Five more had all required messages in the pool but missed the top eight. One had all messages available but required four additions. Failure reasons use the first blocking stage, so constraints may overlap.

The maximum number of retained multi-session marks rises from 135 to 147 of 173. Partial improvements can still leave a question incomplete. In the displacement group three required messages exceed 800 tokens individually and a fourth misses the shortlist. Increasing the accuracy of the final selection cannot fix those four.

## Method and verification

The [audit](../../../experiments/archive_memory/packing_ceiling.py) matched all 206 inputs to the A47 mixed run and rebuilt all 32 misses, verifying the original context hashes. Complete cases already demonstrate feasibility. The diagnostic maximizes the number of marks across the same legal choices, breaking ties by the original scoring rule. It checks up to three incoming messages, 800 incoming tokens, at most one pair eviction, the leading pair, query-term retention, chronological order and 3,200 tokens each for raw and reader context. The two constrained searches hold either the incoming set or the eviction fixed to identify which decisions have to change.

All 270 tests passed. The exported positions and coverage were checked against A47’s cases and marks. No paid calls, new answer grades or production changes.

## What comes next

Follow the [experiment rotation](../README.md#experiment-rotation). **B1 is next** and compares fact updates across changes, corrections and retractions. Then A49 should target the two recoverable incoming choices, with a maximum of 47/64 if eviction stays fixed. Check for losses on assistant replies. A50 should allow a smaller incoming set or no change when a useful prior message is at risk. Further gains beyond 49/64 require changing the shortlist, pool or constraints.

[All groups](summary.csv) · [Case-level diagnoses and witness positions](misses.csv)

## Reproduction

Run from the repository root with A47's offline caches and tokenizer available.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/packing_ceiling.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_packing_ceiling test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~
