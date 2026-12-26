# A34 | Let replies compete across the full candidate pool

**Advance full-pool selection to further testing.** It passed all frozen development checks. In the targeted address probe it recovered all ten replies the companion-only rule recovered, plus ten from other pairs. It preserved all 12 complete multi-session sets from user-first. On the earlier primary cohort it dropped two incoming user clues and spent more tokens.

## How the comparison works

Both variants start with A26's user-first result and keep the highest-scoring newly selected user message. In the sibling variant only that message's assistant companion competes for the other slot. The full-pool variant takes the highest-scoring assistant message anywhere in the frozen candidate pool. A challenger must strictly beat the other selected message's raw cross-encoder score. Ties retain the incumbent. A vacant second slot has no score threshold.

Both variants retain the baseline if the proposal exceeds 800 incoming tokens or 3,200 context tokens, fails standard packing or evicts more original pairs. Neither tries a lower-ranked reply after rejection. The selector sees no annotations. The comparison changes candidate eligibility only.

## A33 development replay

| Policy | Multi-session complete /20 | Incoming user clues displaced vs user-first | Ordinary address + name /24 | Lead removed, address + name /24 | Address pair removed, recovered /24 |
|---|---:|---:|---:|---:|---:|
| User first | 12 | 0 | 24 | 2 | 0 |
| A31 unrestricted | 11 | 2 | 24 | 24 | 20 |
| A32 guarded | 12 | 0 | 24 | 14 | 9 |
| A34 sibling | 12 | 0 | 24 | 14 | 10 |
| A34 full pool | 12 | 0 | 24 | 24 | 20 |

The [A33 address adaptation](../independent-validation/README.md) uses the same 24 histories in all three columns. The ordinary starting context already contains every address and named offer. Removing the top pair usually displaces the offer. Targeted removal moves the marked address pair into the pool deliberately. These interventions measure recovery under stress. They cannot establish natural miss rates.

- Full-pool selection accepted 21 replies after targeted removal. Twenty were correct, all with the named offer retained. Ten successful replies came from outside the leader's pair. The sibling rule recovered none of those ten.
- Of the four misses, the correct reply lost to the incumbent twice (sgd-1_00094 and sgd-2_00070). In the other two cases the highest-scoring assistant reply was wrong. It was accepted on sgd-2_00062 and rejected on sgd-2_00075.
- On multi-session histories the full-pool policy changed two contexts. Nine proposals lost on score, seven would evict more original pairs and two exceeded the input budget. It retained 40/60 marks, matching user-first. Mean incoming tokens rose from 217.80 to 248.80 and reader tokens from 2,741.65 to 2,772.65.

## Earlier development checks

| Policy | Primary complete /42 | Marks /72 | Prior marks evicted | Displaced assistant /21 | Original /6 | Rewritten /6 |
|---|---:|---:|---:|---:|---:|---:|
| User first | 35 | 60 | 2 | 0 | 0 | 0 |
| A31 unrestricted | 34 | 56 | 3 | 18 | 6 | 6 |
| A32 guarded | 35 | 59 | 2 | 16 | 5 | 5 |
| A34 sibling | 35 | 58 | 2 | 16 | 5 | 6 |
| A34 full pool | 35 | 58 | 2 | 17 | 6 | 6 |

The original six stress cases overlap the larger assistant set. Full-pool selection improved on A32 but recovered one fewer displaced assistant mark than A31. Both A34 variants lost an incoming user clue on gpt4_f2262a51 and afdc33df. Both cases were already incomplete. Limiting evictions from the starting context cannot protect a useful second incoming message. Full-pool primary means rose to 288.12 incoming and 2,790 reader tokens versus A32's 220.26 and 2,722.29.

Only the full-pool variant met the [frozen thresholds](freeze.json). The zero-displacement requirement applies to the 20 multi-session cases. It does not cover the earlier primary cohort. The audit reproduced 812 saved controls and checked 1,218 policy contexts across 203 inputs, including repeated and intervened histories. All 193 offline tests passed. No new reader answers, paid calls or production changes. These datasets have guided design decisions. Independent validation remains necessary.

## A35 proposal | Adaptive slot counts

First measure the attainable evidence ceiling with two, three and four incoming messages on the same pools, still capped at 800 incoming and 3,200 total tokens. A33 identified five incomplete multi-session questions requiring more than two additions. Check how many are genuinely recoverable within the pool and both budgets. Separately check whether a third slot could retain the displaced user messages on gpt4_f2262a51 and afdc33df without extra prior evictions. If the ceiling improves, test a label-free policy that preserves both selected user messages and admits a useful third message only when it fits. Keep A34 as the fixed control.

## Reproduction

Use the A26, A28 and A33 caches, local models and saved control results. The [selection code](../../../experiments/archive_memory/second_slot.py) is fingerprinted before scoring.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/second_slot_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Replacement decisions](decisions.csv) · [Clue presence](clues.csv) · [Audit](../../../experiments/archive_memory/second_slot_audit.py) · [Tests](../../../tests/test_second_slot.py)

Decision positions are zero-based. Margin is the challenger score minus the incumbent score. Wins, losses and displaced incoming user clues compare against user-first. The router columns compare against the A27 enhanced rule.
