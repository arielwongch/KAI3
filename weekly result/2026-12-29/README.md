# KAI3 weekly results | 29 December 2026

## Swarm round 6

**Keep the current retrieval controls. Test candidate discovery and speaker attribution next.** On A54, even perfect packing could only fix four of 19 misses. On D6, search recovered a correct reference answer while importing a detail from the wrong speaker. B6 showed the same need to identify who or what a statement is about before changing memory.

| Track | What we tested | Main result | Decision |
|---|---|---|---|
| [A54](a54/README.md) | Reward pairs from two new sessions while holding scores and candidates fixed | 45 → 44 of 64 complete on each shortlist. Zero wins and one loss on the same question. | Keep independent scoring. Look for evidence outside the shortlist. |
| [B6](b6/README.md) | Tie withdrawals to the field and queue delayed reviews | Supported reads rose 528 → 628 of 768 per new synthetic group but fell 680 → 656 on older histories. No mistaken erasures. | Preserve direct amendments and test on fresh wording before adoption. |
| [C6](c6/README.md) | Repack the same six hits, then search for a missing event | Full-question lookup led 29/36 to 28/36 for both variants. Six extra lookups recovered no additional marks in the final contexts. | Test one hit when the first page already covers an event. |
| [D6](d6/README.md) | Grade 20 more LoCoMo questions blind and audit all three D5 evidence transitions separately | Fixed 3,200 and search tied at 5/20 full reference answers. Source review supported 5 and 4 respectively after checking other visible turns. Fixed 6,000 had 4 full, 3 supported. | Keep fixed 3,200 as the local control. Check identity and time for every additional claim. |

### What we learned

**The shortlist limits what packing can accomplish.** In A54, 14 of the 19 misses lacked at least one required message in the available candidates and one more had no legal fit. In C6, the two previous wins depended on short partners outside the top six. A new search did find a marked clue that fit, but a competing hit matched more question words and displaced it. Track discovery, feasibility and final selection separately.

**Better withdrawal handling can break corrections.** B6 routed 12 previously clear amendments to review. A follow-up guard restored automatic reads to 704/768 on both older variants, with the new groups unchanged. That diagnostic used the cases that exposed the regression. Delayed review improved noisy support from 684 to 708/768 under the same 48 credits and perfect simulated decisions. There was no live reviewer.

**A missing annotation can coexist with a supported answer.** Both D5 evidence losses still had answers supported in the actual prompt. The one gain matched the reference but linked a particular puppy to a breeder only indirectly. A second blind assistant agreed on 50 of 51 distinct sample answers. Neither grader was human. The sample excludes the transitions and reuses D4 conversations. A54 and C6 measure evidence on previously seen LongMemEval histories. These results guide development without establishing general accuracy gains.

### Next swarm

The [architecture follow-up](architecture-fixes.md) sets the implementation order, regression cases and acceptance criteria. Start with independent source grading on cached answers. The shorter-answer comparison below follows that audit.

1. **A55** — Keep the four scoring slots. Allocate two to nearby dialogue and two to the least represented parts of the question. Compare newly available evidence, feasible completions and actual losses against A53.
2. **B7** — Freeze the direct-amendment guard. Test independently written corrections, temporary disuse and reinstatements. Skip queued reviews superseded by a newer write, then measure stale reads and mistaken erasures with imperfect review.
3. **C7** — Compare one additional hit against two required hits. Vary search depth separately so the effects can be attributed to the right change.
4. **D7** — Test shorter answers against the same inputs. Audit whether removing extra claims reduces speaker or time errors while retaining every requested item. Seek human calibration for ambiguous source links.

### Verification

All 412 offline tests passed. The track checks covered 384 A54 contexts, 9,216 B6 trace rows, 108 C6 contexts and 69 D6 method comparisons. Replaying [D5](../2026-12-28/d5/README.md) verified the 320 original policy rows and 60 earlier ratings. No production settings changed and no paid reader calls were made.

<details>
<summary>Reproduce the combined regression run from the repository root</summary>

~~~powershell
$env:CHECK_LOCAL_ENCODER='1'
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d6_review test_a54_complement test_b6_review test_c6_packing test_d5_lookup test_a53_context test_b5_review test_c5_events test_d4_answers test_a52_discovery test_b4_verification test_c4_calendar test_d3_lookup test_a51_eviction test_b3_updates test_c3_transfer test_d2_reader test_c2_selective test_b2_wiki test_a50_eviction test_d1_active_lookup test_a49_incoming test_b1_facts test_c1_links test_packing_ceiling test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

</details>
