# A31 | Can two incoming messages share a conversation pair?

**Yes for assistant recovery, with a cost to user evidence.** Allowing both messages improved displaced assistant recovery from 15/21 to 18/21 and recovered all six matched clues under each wording. It left primary completeness at 34/42, evicted three prior marks and displaced two additional incoming user clues. Keep this design experimental.

| Policy | Complete /42 | Primary marks /72 | Prior marks lost | Assistant recovery /21 | Original /6 | Rewrite /6 |
|---|---:|---:|---:|---:|---:|---:|
| Whole pair + keyword | 33 | 56 | 2 | 16 | 5 | 5 |
| User first | 35 | 60 | 2 | 0 | 0 | 0 |
| Enhanced router | 35 | 60 | 2 | 16 | 5 | 3 |
| Individual, distinct pairs | 34 | 58 | 3 | 15 | 5 | 5 |
| Individual, same pair allowed | 34 | 56 | 3 | 18 | 6 | 6 |
| Target | ≥35 | | ≤2 | ≥16 | ≥5 | ≥5 |

Only the last two experimental rows isolate the constraint. The whole-pair control chooses the member by keyword before pricing. The matched original cases are a subset of the stress test. The stress test deliberately displaces the highest-ranked starting pair. It does not measure how often this occurs naturally.

## Why it helped

The optimizer took both members in 23/30 stress cases. It recovered three additional assistant marks and lost none. Four of six previously missed assistant replies fit beside their selected companions without losing marked evidence.

| Stress question | Tokens for both | Result |
|---|---:|---|
| 89527b6b | 735 | Recovered the 622-token assistant reply beside the 113-token user question |
| fea54f57 | 381 | Recovered |
| 8cf51dda | 446 | Recovered under both phrasings |
| 1903aded | 220 | Fit, but the 155-token marked reply ranked tenth. The optimizer kept ranks one and two from separate pairs |
| 18dcd5a5 | 958 | Exceeded the 800-token incoming cap |
| 58470ed2 | 886 | Exceeded the incoming cap |

The [feasibility check](feasibility.csv) forces the two siblings only after actual selection and counts prior evidence losses. One displaced user mark and one rewritten case appear separately in that table. The [A30 trace](../pair-cost/decisions.csv) gives message ranks for the identical distinct-pair control.

## Why primary evidence fell

Both slots went to one pair in 7/42 primary cases. On gpt4_f2262a51, pair 15 took the slot previously occupied by pair 32, leaving zero of five marks. On afdc33df, pair 37 displaced pair 39, leaving one of three. Both sets were incomplete before the change. Neither loss was a new eviction from the starting context. The loss on 3a704032 persisted because both variants chose pairs 147 and 8. Mean incoming tokens rose from 452.05 to 456.29 and mean reader tokens from 2,728.48 to 2,732.45.

## A32 proposal

Start with the A26 user-first selection. When its highest-ranked user turn has a companion, test letting the companion replace the other candidate only if it also ranks in the top two individual messages and the replacement does not increase the number of original pairs evicted. Compare that rule with an unguarded version and A31. Use no labels during selection. Measure losses of previously recovered user clues separately from prior evictions. Keep the targets above and validate independently before rollout.

## Method and checks

The [selector](../../../experiments/archive_memory/allow_companions.py) changes only the distinct-pair constraint on A30's standard individual-message objective. No speaker bonus. The usual optimizer can pick zero, one or two distinct messages, with 800 incoming tokens and 3,200 total tokens under both renderings. The [audit](../../../experiments/archive_memory/companion_audit.py) verified 444 matched controls across 111 inputs and 555 total policy contexts. All 181 offline tests passed. This is development evidence replay with no new answer grading, paid calls or production changes.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/companion_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Freeze](freeze.json) · [Summary](summary.csv) · [Cases and selected pairs](cases.csv) · [Marks](clues.csv) · [Tests](../../../tests/test_allow_companions.py)
