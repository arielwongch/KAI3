# KAI3 weekly results | 27 December 2026

## Round 3 | Which changes transferred?

**A second lexical search recovered four temporal questions on new LongMemEval answer sessions.** The [D3 comparison](d3/README.md) went from 4/12 to 8/12 complete temporal contexts with no changes in the other two categories. Across all 36 questions, coverage rose from 25 to 29. The result needs replication and answer grading. The new decision model searched on 35 questions, missing the cost goal.

| Experiment | Outcome | What we learned |
|---|---|---|
| [A51 · Individual message scores](a51/README.md) | 45/64 multi-session completions, one gain and one loss. About 2.17 seconds extra CPU time per input under load. | A strong message score can protect an irrelevant pair. Keep mixed ranking and shift effort to finding missing candidates. |
| [B3 · Corrections and withdrawals](b3/README.md) | Source-supported synthetic reads rose from 184 to 536 of 640. Zero false writes on 176 negative turns, eight stale claims at withdrawal. | Guarding against negation and uncertain claims helped. Explicit revocation still needs separate handling. |
| [C3 · Same-session neighbors](c3/README.md) | 25/36 complete with or without expansion. Only two of 83 promoted pairs entered the context, and none offered a missing mark. | Placing neighbors after ten pairs leaves little room when only five to ten pairs fit. The chosen neighbors also missed the needed content. |
| [D3 · Predicting missing evidence](d3/README.md) | The learned model matched always searching at 29/36 but saved one lookup. The simple rule reached 28/36 with 26 lookups. | Measure the benefit of the action itself. Missing evidence alone is a weak reason to spend more. |

The C3 and D3 answer sessions passed exclusions by ID and normalized content. Every history still shared some background sessions with earlier cases. One marked turn repeated in a different session. None of the four gains involved that case. The temporal subgroup is small and exploratory. A51 reused development cases. B3 used scripted ground truth on new synthetic language patterns.

### Next experiments

1. Compare a second lexical search, a wider initial retrieval and a date-focused search on independent temporal questions, keeping the reader and scoring protocol fixed. Include the unmodified baseline. The [archived answer replay](d3/README.md#exploratory-answer-replay) suggests that widening selected contexts may save tokens, but allocation by chance remains a plausible explanation.
2. Test whether low-confidence corrections and withdrawals should trigger a source check. Track mistaken erasures separately from stale assertions.
3. Measure whether newly discovered candidates actually contain missing evidence before optimizing selection or eviction again.

No production changes or paid calls. The local regression suite passed 333 tests.

~~~powershell
$env:CHECK_LOCAL_ENCODER='1'
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d3_lookup test_a51_eviction test_b3_updates test_c3_transfer test_d2_reader test_c2_selective test_b2_wiki test_a50_eviction test_d1_active_lookup test_a49_incoming test_b1_facts test_c1_links test_packing_ceiling test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

## Round 2 | What changed

**Same-session neighbors are the strongest near-term retrieval candidate.** On 200 additional LoCoMo questions from the same ten conversations, 163 had evidence annotations. Adjacency completed 129, versus 122 with the unchanged ranking. Nine gains and two losses give an exact two-sided paired p-value of 0.0654. Six of the seven net gains involved one marked turn. Replicate on unseen conversations before changing production.

| Track | Result | Decision |
|---|---|---|
| [A50 · Eviction](a50/README.md) | Charging per removed message traded two wins for two losses and held multi-session coverage at 45/64. Banning eviction fell to 21/64. | Keep mixed ranking. Score the messages in the outgoing pair separately before testing further changes. |
| [B2 · Incremental wiki](b2/README.md) | All 1,280 state checks passed. Rule-based extraction captured 384/472 writes, reaching 136/160 historical and 16/32 current answers on synthetic histories. | Keep the change log. Focus on corrections and withdrawals. Eight missed withdrawals caused eight stale claims. |
| [C2 · Selective links](c2/README.md) | Fixed cross-session links scored 119/163. Selective links and D1 each reached 122/163. Adjacency reached 129/163. | Use adjacency as the next control. Check nearby context on unused conversations and measure answer quality. |
| [D2 · Local reader](d2/README.md) | Qwen2.5 0.5B requested a second search on 450/450 inputs. A later sufficiency prompt used 126/200 follow-up searches and matched the D1 rule's coverage, with 24 extra searches. | Keep the cheaper rule. Test the value of a lookup on tasks with enough evidence of benefit to justify the decision cost. |

C2 and D2 had 120 shared completions on the 163 annotated follow-up questions. Nine were unique to adjacency, three to always searching. Perfect hindsight between the two outputs would reach 132. That leaves little room to justify a costly routing model here.

A50 uses overlapping development variants. B2 tests a synthetic reader with known fields and dates. C2 and D2 measure evidence coverage. None of these tests establishes higher natural-language answer accuracy. The new local Qwen model was downloaded using Ollama. No benchmark text left the machine during inference. No paid calls or production edits.

The combined regression suite passed 310 tests.

~~~powershell
$env:CHECK_LOCAL_ENCODER='1'
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d2_reader test_c2_selective test_b2_wiki test_a50_eviction test_d1_active_lookup test_a49_incoming test_b1_facts test_c1_links test_packing_ceiling test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

## Round 1

**Prioritize date-aware fact retrieval and test how to choose between local context and an archive search.** Keep mixed-speaker packing as the A-series baseline. None of these results establishes a production improvement. A49, C1 and D1 measure evidence coverage. B1 measures answers from scripted synthetic histories.

| Track | Experiment | Finding | Next decision |
|---|---|---|---|
| [A49](a49/README.md) | Prefer three user messages while holding eviction fixed | Multi-session completion rose from 45 to 47 of 64, but displaced reply recovery fell from 18 to 4 of 21. Protecting top replies removed both gains. | A50 should test fewer additions or no replacement when useful prior evidence is at risk. |
| [B1](b1/README.md) | Filter versioned facts by what was known at the requested date | Historical answers rose from 28 to 40 of 40. Both temporal methods scored 40/40 current, so the required stale-answer reduction was unmet. | B2 should stress automatic updates, delayed reports and distractors before the final cutoff. Check current-view replay and storage cost. |
| [C1](c1/README.md) | Promote one-hop links between paired dialogue notes | Cross-session and shuffled links both fell from 103 to 98 of 156. Same-session neighbors reached 105. | C2 should compare selective neighbor expansion with D1 on held-out histories. |
| [D1](d1/README.md) | Request an optional second search using a local rule | Selective search scored 104/156 on LoCoMo and 29/42 on LongMemEval, up from 103 and 26. Always searching reached 30/42 on LongMemEval. | D2 should compare a reader-requested lookup with the rule and always-search controls. Include decision costs. |

## What the two LoCoMo experiments reveal together

The [cross-check](../../experiments/archive_memory/d1_compare.py) matched all 200 baseline rows on required, found, complete and token counts. On the 156 annotated cases, adjacent pairs rescued `conv-26-14` and `conv-48-0`. Selective lookup rescued `conv-44-13`, `conv-49-6` and `conv-49-7`. There was no overlap. Both selective losses remained complete with adjacency.

A hindsight choice between adjacency and selective lookup would reach **108/156**. That is an upper bound for these two outputs, requiring labels. Test a prospective rule on unused histories. Include unmodified retrieval and report any losses. [All changes](lookup-changes.csv) also includes the LongMemEval comparisons.

## Scope and verification

The research swarm ran four offline tracks in parallel. D takes over the active lookup work originally listed under C2 in the [rotation](../2026-12-26/README.md#experiment-rotation). Historical notes retain the original plan. The [December 27 third-party review](../../reports/architecture-reviews/2026-12-27.md) informed B1's correction and retraction controls. The A17 blind human review remains pending. No paid calls, new model answer grades or production edits were made.

The combined regression suite passed 289 tests. Run from the repository root with local model caches.

~~~powershell
$env:CHECK_LOCAL_ENCODER='1'
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d1_active_lookup test_a49_incoming test_b1_facts test_c1_links test_packing_ceiling test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~
