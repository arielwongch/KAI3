# A44 | Can eight candidates cover both speakers?

26 December 2026 · LongMemEval S · 104 ordinary histories and 30 assistant stress histories

**No fixed shortlist met all four targets.** On the original retrieval pool, mixed ranking and reserving two reply positions each recovered 18 of 21 displaced assistant clues. They completed 45 and 44 of 64 multi-session questions respectively, below the target of 47. The strongest user-only rule completed 48 but could not restore an assistant message.

| Pool | Eight candidates | Temporal /20 | Updates /20 | Multi /64 | Multi marks /173 | Displaced replies /21 |
|---|---|---:|---:|---:|---:|---:|
| Original | Users | 18 | 20 | 48 | 140 | 0 |
| Original | Mixed | 18 | 20 | 45 | 135 | 18 |
| Original | Six users, two replies | 18 | 20 | 44 | 135 | 18 |
| Neighbors | Users, A43 control | 18 | 20 | 47 | 141 | 0 |
| Neighbors | Mixed | 18 | 20 | 45 | 138 | 1 |
| Neighbors | Six users, two replies | 18 | 20 | 44 | 138 | 1 |

Complete means the context contains all annotated evidence. The final column measures only displaced assistant messages, not all 30 stress questions. No reader calls, answer grading or production changes. These are reused development histories.

## Why the stress-test order matters

A26 removes the highest-ranked prior pair and appends it to the retrieval pool. The A42 neighbor rule replaces entries from the tail. When applied after relocation it removed 20 of 21 displaced assistant clues before ranking. Both mixed and reserved policies recovered the one that survived. This is a consequence of the stress-test construction and should not be extrapolated to ordinary retrieval.

| Order for mixed or reserved | Lost from pool | Lost at shortlist | Lost at packing | Recovered |
|---|---:|---:|---:|---:|
| Original pool | 0 | 1 | 2 | 18 |
| Relocate, then substitute neighbors | 20 | 0 | 0 | 1 |
| Substitute neighbors, then relocate | 0 | 1 | 2 | 18 |

The last row is a sensitivity check. All three orders used the same number of candidates and the same packing limits. On the original pool the mixed rule retained all 17 displaced replies recovered by A34 and added position 371 on 16c90bf4.

## Where the remaining evidence went

- **Two replies exceeded the budget.** On 18dcd5a5 and 58470ed2 the missing replies ranked first but cost 830 and 820 tokens including overhead. Neither could fit by itself under the 800-token incoming limit.
- **One reply lost at two stages.** On 1903aded the 155-token reply ranked tenth overall and eighth among replies. A diagnostic replaced the eighth mixed candidate with it. A feasible context included it, but scored 1.8216 against the winner’s 1.8298. Increasing eligibility alone would not guarantee admission.
- **Multi-session losses came from multiple stages.** Original mixed lost three complete cases against original users with no wins. It evicted a prior mark on d6062bb9 and omitted shortlisted user clues during packing on a08a253f and bc149d6b. The reserved rule lost four completions. On the neighbor pool it lost three versus the A43 control. Fixed reservation did not solve the tradeoff.
- **Extra replies used more context.** Original mixed offered 299 assistant candidates across 64 multi histories and packed 31. Reservation offered 128 and packed 26. Average reader size rose from 2,750 tokens for original users to 2,832 for mixed and 2,826 for reserved. All ordinary variants tied at 37/39 temporal marks and 40/40 update marks.

## Controls and checks

The primary policy reserved two reply candidates within the neighbor pool. Mixed took the top eight individual scores across roles. Reserved took six user messages and two replies with backfill if a role was scarce. User-only took the top eight users. All used the same independent A40 relevance objective, at most three incoming messages, one prior pair eviction, 800 incoming tokens and 3,200 tokens each for raw and reader contexts. A candidate slot does not guarantee a place in the packed context.

All 104 A43 user-only hashes matched. Checks covered 894 contexts, including the sensitivity runs, and reconciled the 21 displaced reply positions against A43. All 249 tests passed. Labels were used only in evaluation and the explicit post-run diagnostic.

## A45 recommendation

Test conditional reply admission on the original pool. Compare the two fixed controls with a frozen rule that uses only question wording and the strongest reply’s score relative to the user candidates. Never use benchmark question types or labels for routing. Start with the user-only pack and allow a mixed pack only when the query points to a prior response. Track which of the three multi-session regressions return and whether the 18 displaced replies survive. Keep the 18 temporal, 20 update, 47 multi and 17 displaced-reply minimums. Add an ordinary assistant cohort to check for unrelated evictions. Treat long-reply span selection as a separate experiment requiring evidence annotations finer than whole messages.

## Reproduction

Run from the repository root with A26 and A38–A43 caches and the pinned local model.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/speaker_shortlist_scores.py
venv/Scripts/python.exe experiments/archive_memory/speaker_shortlist_audit.py
venv/Scripts/python.exe experiments/archive_memory/speaker_shortlist_misses.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Settings](freeze.json) · [Summary](summary.csv) · [Assistant flow](assistant-flow.csv) · [Missing replies](misses.csv) · [Cases](cases.csv) · [Marked messages](marks.csv) · [Paired results](paired.csv) · [Changes](changes.csv)
