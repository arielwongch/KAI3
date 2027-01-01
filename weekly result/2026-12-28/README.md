# KAI3 weekly results | 28 December 2026

## Swarm round 5

**Test how we pack evidence before adding another search.** A53 found previously hidden clues, yet no additional question had all its evidence. In C5 both gains came from making room for a clue already ranked second. In D5 a second search changed all 80 contexts and produced no clear improvement in answer overlap. Keep the mixed ranking and fixed 3,200-token local reader as controls.

| Track | Experiment | Result | What to carry forward |
|---|---|---|---|
| [A53](a53/README.md) | Use nearby dialogue to find indirect messages | Found 6/13 missing clues. Independent scoring retained three, tying 45/64 complete. Blending scores fell to 39/64. | Use neighbors to find candidates. Score each message on its own. |
| [B5](b5/README.md) | Recognize withdrawals and ration review | Supported reads rose from 576 to 680 of 768 per synthetic variant. Review precision fell from 16/16 clean to 8/32 noisy. | Keep testing the writer. Check whether the change refers to the field before spending review capacity. |
| [C5](c5/README.md) | Reserve space for both events in a comparison | Two gains and four losses took full-question lookup from 29/36 to 27/36 complete. | Compare packing alone with searching only for the missing event. |
| [D5](d5/README.md) | Generate LoCoMo answers after a second search | Complete evidence fell from 58/80 to 57/80. Mean token F1 moved from 0.1752 to 0.1737. Blind assistant review scored 5 vs 6 full answers out of 20. | Keep the smaller fixed control and independently check answer quality and source support. |

### What the results establish

A53 and C5 replay different LongMemEval samples. B5 uses 16 matched synthetic histories with and without incidental wording. Its automatic results exclude simulated review. Twelve stale claims remained at withdrawal in each variant. D5 separates a second retrieval step from D4's initial budget comparison, following the [architecture review](../../reports/architecture-reviews/2026-12-28.md). It reuses D4's questions and controls. Only the 80 lookup answers were newly generated. The 20-question review was reference-based and has no independent human grades. These experiments guide the next design and do not establish a general benchmark improvement.

### Round 6 priorities

1. **A54 and C6** — Hold the token cap and candidates fixed. Compare existing packing with selecting complementary pairs that fit together. Then test targeted search when one event appears absent. Report lost complete cases separately from gains.
2. **B6** — Test whether the withdrawal verb applies to the stored field. Include unrelated subjects, previously missed paraphrases and delayed review of denied turns. Measure stale values, mistaken erasures and useful reviews at the same budget.
3. **D6** — Blindly grade a fresh sample for correctness, then inspect source support. Audit the three D5 evidence changes separately. Only compare a new packing policy with the fixed reader after measuring what the policy displaces.

### Verification

The combined offline regression run passed 386 tests. D5 replay verified 320 policy rows and 60 method grades. Each track links its protocol, results and reproduction commands. No production defaults changed.

<details>
<summary>Combined test command from the repository root</summary>

~~~powershell
$env:CHECK_LOCAL_ENCODER='1'
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d5_lookup test_a53_context test_b5_review test_c5_events test_d4_answers test_a52_discovery test_b4_verification test_c4_calendar test_d3_lookup test_a51_eviction test_b3_updates test_c3_transfer test_d2_reader test_c2_selective test_b2_wiki test_a50_eviction test_d1_active_lookup test_a49_incoming test_b1_facts test_c1_links test_packing_ceiling test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

</details>

## Swarm round 4

**Keep the mixed ranking and use 3,200 tokens as the local reader control.** On 80 new questions, increasing the initial context to 6,000 tokens recovered four complete evidence sets. Only one of those four answers improved in token overlap. The fixed smaller budget had the best mean token F1 and used the fewest tokens. Automated overlap is an imperfect proxy for answer quality.

| Track | What we tested | Outcome | Next decision |
|---|---|---|---|
| [A52](a52/README.md) | Add full-history lexical candidates to the eight-message shortlist | 45/64 complete, tied with mixed ranking. None of 247 candidates recovered a missing mark. | Use surrounding dialogue to identify indirectly referenced user messages inside retrieved sessions. |
| [B4](b4/README.md) | Verify proposed changes and flag uncertain turns for review | Supported synthetic reads rose from 336 to 544 of 640. No mistaken erasures, but 12 stale values at withdrawal. | Improve withdrawal detection and test review precision on natural negative examples. |
| [C4](c4/README.md) | Use session dates in a second lexical search | Calendar preferences tied lexical lookup at 29/36. Combining them with day diversity fell to 28/36. | Retrieve each event separately for comparison questions. Preserve evidence from the same day. |
| [D4](d4/README.md) | Choose the initial context size for Qwen2.5 0.5B | Fixed 3,200 scored 0.175 mean token F1 versus 0.147 at 6,000. The two adaptive rules scored 0.164 and 0.166. | Calibrate grades with blind review and test a stronger reader before adopting a budget rule. |

### Why the outcomes differ

**Discovery and ranking.** In A52, 12 of the 13 absent marks had no content-word overlap with the question. Twelve came from sessions already represented in the candidate pool or prior context. In C4, each of the four remaining temporal failures had a relevant pair that would fit after the protected first page. Three ranked second or third. These are label-assisted diagnoses of different problems. A52 needs a way to find the clue. C4 needs a better way to prioritize clues already retrieved.

**The review queue.** In B4, perfect intervention on 24 flagged turns would have raised supported reads to 628/640. This is a reference-based upper bound. There was no live reviewer. Adding innocuous uses of trigger words raised flags from 24 to 56 with the same 24 errors. The automatic verification result is the deployable comparison in this synthetic exercise.

**Measurement.** A52 and C4 replay known LongMemEval cases and count annotated evidence. B4 uses new synthetic histories. D4 generated 160 fresh answers locally from previously used LoCoMo conversations. It excluded known question texts and measured initial context allocation, consistent with the distinction in the [third-party review](../../reports/architecture-reviews/2026-12-28.md). Measuring how a second lookup changes answers would require generating and grading that additional context arm.

### Next experiments

1. Pair the A52 and C4 findings in a retrieval test with separate controls for session-aware search and event-specific search. Count newly discovered evidence, evidence that survives packing and losses on existing successes.
2. Add a blind answer review for the fixed and adaptive budgets. Sample cases where verbosity, missing facts, wrong dates and incomplete lists could affect scores. Test the actual second-search context in a separate arm.
3. Evaluate conservative withdrawal detection and a bounded review queue with independent wording. Track false erasures, remaining stale values and reviewer effort.

[Previous round](../2026-12-27/README.md) · 360 regression tests passed. All model inference was local. No production changes or paid calls. The A52, B4 and C4 protocols were set on December 27 before the interruption. The completed results are filed here.

~~~powershell
$env:CHECK_LOCAL_ENCODER='1'
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d4_answers test_a52_discovery test_b4_verification test_c4_calendar test_d3_lookup test_a51_eviction test_b3_updates test_c3_transfer test_d2_reader test_c2_selective test_b2_wiki test_a50_eviction test_d1_active_lookup test_a49_incoming test_b1_facts test_c1_links test_packing_ceiling test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~
