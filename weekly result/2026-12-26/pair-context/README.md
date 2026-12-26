# A37 | Scoring a user message with its surrounding dialogue

26 December 2026 · LongMemEval and adapted SGD

**Advance the equal-weight blend to fresh validation.** It completed one additional multi-session question while retaining every previously selected evidence mark. The improvement comes from a single decision. Keep A35 as the control and leave production unchanged.

| Selector | Multi complete /20 | Marks /60 | Mean reader tokens | Primary complete /42 | Marks /72 | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| A35 user rank | 13 | 41 | 2823.05 | 35 | 59 | 2842.19 |
| Blend | 14 | 42 | 2822.80 | 35 | 59 | 2839.48 |
| Pair | 14 | 42 | 2827.95 | 35 | 59 | 2841.98 |
| Guarded blend | 14 | 42 | 2822.80 | 35 | 59 | 2842.19 |

The blend reached A35’s fixed-context three-slot ceiling of 14 complete multi questions, with 42 of the 43 attainable marks. The more flexible three-slot ceiling was 15 complete. Mean reader cost was essentially unchanged. All variants passed the frozen checks, preserving 17/21 displaced assistant clues on stress, 6/6 on each matched wording, 20/24 targeted recoveries and 24/24 original SGD links.

## Where the result came from

Eleven of 20 multi questions offered at least two feasible optional messages. Only two offered a choice between marked and unmarked evidence. No other replay group had such a choice. This makes primary and stress scores useful regression checks but weak tests of the new ranking rule.

- **d851d5ba** had two candidates indistinguishable by A36’s novelty and session features. Position 405 ranked third as a user and fourth as a pair, totaling 7. Marked position 399 ranked fourth as a user and second as a pair, totaling 6. The blend chose 399 and completed the question without adding the reply.
- **gpt4_2ba83207** retained marked position 271. Both ranks favored it over 410, preserving the completion that A36’s abstention rule lost.

Pair alone changed six multi selections and ten primary selections. The blend changed one and three respectively for the same coverage. In all three primary changes the new reply scored above its user, with zero marked gains or losses. Guarding prevented these changes. Neither decisive multi case had a higher-scoring reply, so this replay gives no evidence that the guard protects against a real loss. The unguarded blend is the simpler candidate with fewer changes than pair alone.

All 203 A35 hashes matched. A separate check matched the A36 candidate positions, ranks, costs and feasibility outcomes, then reconciled all 812 contexts against the restored evidence and each selected addition.

## A38

Freeze the blend as the primary comparison against A35. Select previously unused LongMemEval multi-session questions by ID before inspecting labels, excluding earlier cohorts. Report paired wins and losses, marks, prior evictions, reader tokens, and how often competing feasible candidates differ in evidence value. Keep the guarded blend secondary. If the fresh sample has few decisive choices, report that uncertainty and expand the sample before promotion. Evaluate answer accuracy separately after retrieval validation.

## Design and checks

We kept A35’s original context and user restoration, then ranked its optional third message. Each candidate received its user rank and its whole-pair rank within the same shortlist of up to four users. A singleton used its own score. Lower rank wins and ties favor the higher-ranked user.

- **Blend** minimizes the sum of the two ranks.
- **Pair** uses just the whole-pair rank after shortlisting.
- **Guarded blend** substitutes the worse of the two ranks for the pair rank when the reply alone scores above the user. This removes the direct bonus in that case. Comparing individual scores is only a proxy for how much the reply influences the pair.

The selector reuses cached relevance scores and adds only the user text. All four policies including A35 have the same maximum of three incoming messages, 800 incoming tokens and 3,200 tokens in both raw and reader views. We froze code and thresholds before replay. The selector never sees evidence labels.

These are offline development replays on LongMemEval and adapted SGD. The 203 input variants include rewrites and deliberately displaced evidence. Groups overlap and should be interpreted separately. No paid calls, answer grading or production changes.

## Reproduction

Run from the repository root with the existing local caches. All 210 tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/pair_context_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Candidate scores and choices](decisions.csv) · [Frozen thresholds and fingerprint](freeze.json)

