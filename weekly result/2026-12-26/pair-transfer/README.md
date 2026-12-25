# A38 | Does pair-aware ranking transfer?

26 December 2026 · LongMemEval S · 64 previously unused multi-session questions

**Keep A35 as the baseline.** A37’s equal-weight blend changed four contexts and produced zero wins, zero losses and 64 ties on complete evidence. It used 68 more reader tokens across the cohort. The one-question gain on the earlier 20 cases did not repeat. This result gives us no basis to promote the blend or claim equivalence across future samples.

| Selector | Complete /64 | Marks /173 | Changed vs A35 | Prior marks lost | Mean incoming | Mean reader |
|---|---:|---:|---:|---:|---:|---:|
| A35 user rank | 41 | 132 | 0 | 7 | 359.67 | 2771.27 |
| A37 blend, primary | 41 | 132 | 4 | 7 | 360.83 | 2772.33 |
| Guarded blend | 41 | 132 | 0 | 7 | 359.67 | 2771.27 |
| Pair rank alone | 41 | 131 | 13 | 7 | 359.69 | 2771.47 |

All three alternatives tied A35 on each question’s complete/incomplete outcome. With no discordant outcomes, the paired exact test has no directional information. Pair-only ranking gained one mark and lost two on questions that remained incomplete. The guarded blend reproduced every A35 context hash.

## Why changing the third message had little effect

After the fixed choices and restoration, the contexts held 124 marks. Forty-two questions had room for an optional message. Of those, 38 had multiple feasible choices and seven had both marked and unmarked options. A35 and the blend picked up eight of nine possible extra marks. Even selecting with labels from that same feasible shortlist would yield **41 complete questions and 133 marks**. The one remaining mark would not complete its question.

## Where the 23 misses came from

A separate diagnostic used labels to reconsider all incoming messages and drop whole prior pairs only when they contained no required evidence. It found concrete contexts for **52/64** under the same three-slot, 800 incoming and 3,200 raw and reader caps. This ceiling relaxes the ranking and original packing rules. It measures available headroom, not an expected model score.

| First limiting condition | Cases | Implication |
|---|---:|---|
| Missing evidence outside the pool | 9 | Retrieval missed 13 required messages. |
| All evidence available but more than three additions needed | 3 | The slot cap prevents completion. |
| Feasible with different packing or selection | 11 | Three needed no additions, seven needed one, and one needed three. |

The initial context was complete on 19 questions. Expansion preserved 16 of them and completed 25 others. All seven prior evidence evictions occurred among the 11 recoverable misses. Three previously complete cases lost a required message during expansion (a4996e51, 5025383b, gpt4_d12ceb0e). The other eight feasible misses each have a witness that drops only one unmarked prior pair.

## A39 recommendation

Test the **decision to evict** before tuning third-message rank again. Keep the same pool and budgets. Compare A35 against retaining the initial context, forbidding eviction, and allowing one replacement only when the incoming candidate beats the outgoing pair on the same relevance scorer. Include the cost of scoring prior pairs. Track initial completions retained, new completions, total marks, reader tokens and prior marks lost. A useful development result would exceed 41 complete while retaining at least 132 marks and losing fewer than seven prior marks. These 64 questions are now development data. Reserve an independent source for subsequent validation.

## Scope and verification

We froze the policy fingerprints and selected every remaining eligible history in A33’s deterministic order before scoring. Exclusions covered earlier question families, abstentions, duplicate questions, and shared answer-session IDs or identical answer-session text. This does not rule out shared distractors. The primary outcome was paired complete evidence for the A37 blend versus A35. Other selectors and the label-aware ceiling are diagnostic.

All 256 contexts passed the budget and selection checks. All 215 tests passed. Models and benchmarks ran locally. No reader calls, answer grading or production changes. The complete-evidence rate of 64.1% is a retrieval measurement.

[Manifest](multi-cohort.json) · [Summary](summary.csv) · [Paired results](paired.csv) · [Cases](cases.csv) · [Decisions](decisions.csv) · [Opportunities](opportunities.csv) · [Feasible contexts](witnesses.csv)

### Reproduction

Run from the repository root with the local benchmark and model caches. The first command resumes from validated per-question cache files.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/pair_transfer.py
venv/Scripts/python.exe experiments/archive_memory/pair_transfer_audit.py
venv/Scripts/python.exe experiments/archive_memory/pair_transfer_ceiling.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

