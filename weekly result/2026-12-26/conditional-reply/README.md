# A45 | Conditional admission of assistant replies

26 December 2026 · LongMemEval S · 170 input variants

**The conditional rule reached both A44 stretch targets on the same policy.** It completed 48 of 64 multi-session questions and recovered 18 of 21 deliberately displaced replies. It matched the strongest fixed control on the temporal and update groups. Advance to a wording robustness test. These development replays do not establish generalization or answer accuracy.

| Route | Temporal /20 | Updates /20 | Multi /64 | Displaced replies /21 | Ordinary assistant /30 | Matched original → rewrite /6 |
|---|---:|---:|---:|---:|---:|---:|
| User only | 18 | 20 | 48 | 0 | 29 | 0 → 0 |
| Always mixed | 18 | 20 | 45 | 18 | 29 | 6 → 6 |
| Wording only | 18 | 20 | 48 | 17 | 29 | 5 → 3 |
| Score only | 18 | 20 | 45 | 18 | 29 | 6 → 6 |
| Conditional | 18 | 20 | 48 | 18 | 29 | 6 → 5 |

Complete means every annotated clue is in the packed context. The displaced column counts missing assistant messages recovered across 30 stress histories. Ordinary and stress use the same questions with different starting contexts. The matched six are a subset of stress. Do not pool columns.

## The rule

The policy sees the question and ranked individual relevance scores from the original retrieval pool. It selects either the eight highest-scoring users or the eight highest-scoring messages across both speakers. Only the selected shortlist needs packing in deployment. Both paths were evaluated here for paired comparison.

1. A direct reference to a prior response under the existing A27 enhanced wording rule selects mixed ranking.
2. Otherwise a second-person or output cue selects mixed ranking if the best reply strictly beats the third user.
3. A recall cue alone needs the best reply to beat the highest-scoring user. All other questions use the user-only path.

The wording control uses only step 1. The score control uses only the third-user comparison without a wording requirement. No category, question ID or evidence label reaches the router. The original three-message, one-eviction, 800 incoming and 3,200 raw and reader token limits are unchanged.

## What worked

- **Prevented all three A44 multi-session regressions.** The conditional policy chose user-only on d6062bb9, a08a253f and bc149d6b. It won three cases and lost none relative to always mixed (61 ties, exact paired p = 0.25). It retained 140/173 marks versus 135 and used 2,750 versus 2,832 mean reader tokens. The small number of changed outcomes warrants caution.
- **Scores alone admitted too many replies.** They chose mixed ranking on 56/64 multi histories, compared with 1/64 for the conditional rule. Both routed all 30 stress questions to mixed. This near separation by question style may be specific to the benchmark.
- **Recovered the same 18 displaced replies as always mixed.** The stress contexts were identical. A44’s three misses remain, including two replies larger than the full incoming budget. The conditional rule also retained 37/39 temporal marks and 40/40 update marks.

## What failed

- **Paraphrase sensitivity.** The rewrite of 8cf51dda referred to a document the participants drafted together. The frozen wording rules missed that attribution. The best reply beat the third user but not the first. The question switched to user-only and lost its clue, although mixed ranking still recovered it. The conditional rule gained two rewrite completions over wording alone but trailed always mixed by one.
- **One prior loss on ordinary assistant questions.** All 30 ordinary histories started complete. Every variant evicted the required message on c4f10528 and ended at 29/30. The frozen no-loss gate compared against user-only, so it passed. Preserving all initially complete histories remains an open goal. This ordinary cohort tests retention only because none started with a missing assistant clue.

## A46 recommendation

Freeze A45 and challenge it with independently prepared paired formulations. Include indirect references to shared drafts and first-person facts phrased as requests for help. Keep the same underlying evidence and compare original and rewritten retrieval with both fixed controls. Measure route flips, reply recovery, false mixed admissions and prior evidence loss separately. Require at least 48/64 multi completions, 18/21 displaced replies, and no additional ordinary losses before fresh validation. Investigate c4f10528 separately by testing a no-eviction option when evidence for replacement is weak. Avoid tuning a phrase list to the six known rewrites.

## Verification and reproduction

The run reproduced all 268 A44 original-pool control contexts and metrics across 134 histories, then added 30 ordinary histories and six rewrites. All 850 policy outputs and 30 repeated matched-subset rows were checked against their chosen control hashes and budgets. All 255 tests passed. The audit uses local models and caches. No paid reader calls or production changes.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/conditional_reply_scores.py
venv/Scripts/python.exe experiments/archive_memory/conditional_reply_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Settings](freeze.json) · [Summary](summary.csv) · [Paired comparisons](paired.csv) · [Routing signals](routes.csv) · [Cases](cases.csv) · [Marks](marks.csv) · [Changes](changes.csv)
