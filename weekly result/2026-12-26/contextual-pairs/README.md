# A43 | Does reading nearby messages together improve selection?

26 December 2026 · LongMemEval S · 104 development histories

**Keep independent scoring as the control.** Joint scoring fixed one temporal miss, broke one previously complete temporal case and lost two multi-session completions. Both simpler preferences performed worse. None met the frozen requirement of 19 temporal and 20 update completions with zero prior marks lost across those groups.

| Rule on the same eight users | Temporal complete /20 | Marks /39 | Updates complete /20 | Marks /40 | Multi complete /64 | Marks /173 |
|---|---:|---:|---:|---:|---:|---:|
| Independent | 18 | 37 | 20 | 40 | 47 | 141 |
| Same session | 17 | 36 | 19 | 39 | 44 | 137 |
| Nearby in session | 17 | 36 | 19 | 39 | 44 | 136 |
| Joint cross-encoder | 18 | 37 | 20 | 40 | 45 | 139 |

All figures measure annotated evidence presence. These cohorts have been used for development. The small number of changed outcomes limits generalization. There were no reader calls or production changes.

## Why the temporal result stayed flat

- **Recovered gpt4_ec93e27f.** Scoring positions 125 and 133 together added 0.00372, enough to reverse the earlier 0.00073 gap. All three bonuses brought 125 into the context.
- **Still missed gpt4_f420262d.** None of the three nearby combinations involving position 368 scored above the stronger individual message. Even the pair of marked messages at 364 and 368 received zero bonus. The fixed bonuses favored a cluster that included 370 instead of 368.
- **Regressed on gpt4_6ed717ea.** Independent scoring selected position 219. Joint scoring added 221 and 225, earned a combined bonus of 1.056 and evicted a different prior pair containing marked position 143. The original context had been complete. This was the only prior mark lost on the two A41 groups.

Joint scoring changed five temporal contexts (one win, one loss) and two update contexts (no change in completeness). On multi-session questions it changed 13 contexts with no wins and two losses. In 46a3abf7 and 81507db6 the outgoing pairs were unchanged, but nearby messages crowded out required positions 77 and 153 respectively. A high score for a pair does not establish that both messages contribute new evidence.

## Wider retrieval and the assistant limitation

The A42 four-user control tied the independent eight-user rule on both A41 categories. On the additional multi-session replay, eight independent user candidates completed 47 questions versus A40’s 45, with three wins and one loss. Prior marks lost increased from one to two. This comparison changes both the proposal process and the candidate pool. It cannot isolate the contribution of neighbors.

All four A43 rules admit only user messages. On A34’s saved relocation stress test, 21 marked assistant messages were absent from the initial context. The maximum number these rules could reintroduce is **0/21**. A34’s mixed-speaker policy recovered 17/21. This is a structural upper bound from the saved labels, not a new assistant-reader run. A user-only policy is unsuitable as a general replacement.

## Method and measured costs

We froze the eight highest-ranked user messages from the A42 neighbor pool. For the additional 64 multi-session histories we reconstructed that pool from A38 and reused A39 prior scores. All rules retained the A40 objective and protections with at most three additions, one whole-pair eviction, 800 incoming tokens and 3,200 tokens in each context view.

Same session adds 0.05 per selected pair from one session. Nearby requires those positions to be at most eight messages apart. Joint instead scores both messages in chronological order with the same local cross-encoder and adds only the positive difference above the stronger individual score, using A12's transformed relevance. Pair bonuses accumulate only when both members are selected. Intervening turns are excluded.

| Median milliseconds per history | Independent pack | Session pack | Nearby pack | Joint scoring alone | Joint scoring + pack |
|---|---:|---:|---:|---:|---:|
| Temporal | 521 | 136 | 108 | 202 | 523 |
| Updates | 161 | 118 | 114 | 187 | 484 |
| Multi-session | 383 | 139 | 133 | 156 | 485 |

The model scored 367 candidate pairs. Totals are medians of per-history sums. Packing times vary because the exact search checks candidates in score order until a feasible winner and any tied candidates are resolved. Timings exclude shared retrieval and cached individual and prior scoring. They are single local CPU observations.

All 40 A42 control hashes matched. Checks covered 416 policy contexts, score contributions, budget limits, and all 243 tests passed.

## A44 recommendation

Restore assistant eligibility under the same eight-candidate cap. Compare independent user ranking with a mixed top eight and a shortlist reserving two positions for replies. Keep the original retrieval pool as a control so neighbor substitution cannot silently remove the displaced reply. Audit where each marked reply drops out of the pool, shortlist or final pack. Require at least 17/21 displaced assistant marks without sacrificing 18 temporal, 20 update and 47 multi-session completions before fresh validation.

## Reproduction

Run from the repository root with the local models and A38–A42 caches.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/contextual_pairs_scores.py
venv/Scripts/python.exe experiments/archive_memory/contextual_pairs_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Settings](freeze.json) · [Summary](summary.csv) · [Paired outcomes](paired.csv) · [Cases](cases.csv) · [Changes](changes.csv) · [Pair scores](links.csv) · [Timing](timing.csv) · [Costs](costs.csv) · [Assistant bound](assistant-bound.csv)
