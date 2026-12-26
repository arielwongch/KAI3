# A36 | Choosing when to add a third message

26 December 2026 · LongMemEval and adapted SGD

**Keep A35 as the experimental baseline.** None of the five variants gained a marked message. Both variants that could abstain lost one complete multi-session question. The savings were small relative to the full reader context.

| Selector | Multi complete /20 | Marks /60 | Mean reader tokens | Primary complete /42 | Marks /72 | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| A35 relevance | 13 | 41 | 2823.05 | 35 | 59 | 2842.19 |
| Terms | 13 | 41 | 2823.05 | 35 | 59 | 2844.64 |
| Sessions | 13 | 41 | 2825.85 | 35 | 59 | 2842.90 |
| Both | 13 | 41 | 2825.85 | 35 | 59 | 2843.05 |
| Gate | 12 | 40 | 2790.15 | 35 | 59 | 2816.57 |
| Both_gate | 12 | 40 | 2790.15 | 35 | 59 | 2817.64 |

The gate reduced optional additions from 12 to 2 on multi and 26 to 10 on primary. Mean reader cost fell by 32.9 tokens (1.17%) and 25.62 tokens (0.90%) respectively. Only the ungated variants met the frozen thresholds, including 13 multi completions and 59 primary marks. Assistant recovery stayed at 17/21 on stress, 6/6 on each matched wording and 20/24 on targeted SGD. All 24 original SGD links survived.

## Why the variants failed to improve

- **d851d5ba** had two feasible choices. Positions 405 and 399 each matched two query terms, introduced zero new terms and came from a session outside the incoming selection. They received identical bonuses. Relevance rank 3 beat rank 4, so every variant picked unmarked 405 over marked 399. Reweighting these two bonuses cannot reverse that decision.
- **gpt4_2ba83207** needed position 271. It repeated a single query term from an already represented session. Both gates rejected it, losing the only multi completion A35 gained over restoration alone. A repeated topic can still carry a distinct fact.
- Across the 1,218 policy contexts, a separate check reconciled selected candidates and mark counts with the saved A35 restoration rows. Only the two gated decisions on the second question lost a mark. The small number of decisive examples limits any general conclusion.

## A37

Test whether local dialogue context helps distinguish equally novel candidates. Keep the A35 pool, restoration, three slots and budgets fixed. Compare message relevance with a frozen blend of message rank and the existing whole-pair rank. Use the adjacent reply for scoring only. Measure how often it corrects or introduces errors when the reply carries most of the relevance. Track 399 versus 405 and preservation of 271 as diagnostics. Require at least 13/20 multi, 35/42 primary and 59 primary marks with unchanged assistant checks. Require a coverage improvement or a measured token saving before advancing to a fresh cohort.

## What changed

The label-free selector locks A34’s context and the A35 restoration step. With space left it considers the same top four user messages by cached relevance as A35. All trials respect the three-message limit, 800 incoming tokens, and 3,200 tokens in each of the raw and reader views. A trial can add one message without removing any history.

All scores start at negative relevance rank. Terms adds two points per new query term, capped at four points. Sessions adds 1.5 points for a different session with at least one query term. Both combines the bonuses. Ties favor the higher relevance rank. Novelty and session coverage are measured against the incoming messages already selected. Gate keeps relevance order and requires a new query term or a different session with at least two matching terms. Both_gate applies that rule and both bonuses. We froze the selector fingerprint and thresholds before replay.

Every A35 baseline context matched its saved hash across 203 variants. Groups include stress tests and rewrites of the same material, so their scores should be read separately. Labels were used only for evaluation. This is a development replay measuring evidence presence and token use. It cannot establish answer quality or generalization. No external reader calls or production changes.

## Reproduction

Run in the repository root with the existing local caches. All 204 tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/third_message_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Per-question results](cases.csv) · [Candidate decisions](decisions.csv) · [Frozen settings](freeze.json)

