# A42 | Wider user shortlists and neighboring dialogue

26 December 2026 · LongMemEval S · 40 A41 development histories

**Keep the four-user shortlist as the low-cost experimental control.** Replacing some pool entries with neighbors and offering eight users made complete temporal evidence feasible on all 20 questions. The frozen net-relevance rule still completed 18. No variant changed which marked messages were retained relative to A40. The broader search cost more and exposed two ranking failures.

## Temporal reasoning

Each row covers 20 questions. Feasible means a context with all marks actually passed the packing rules. It uses labels only for the diagnostic. Selected measures what the label-free policy chose.

| Pool and width | All marks available in prior + pool | Feasible | Selected | Marks /39 | Mean reader tokens | Median packing ms |
|---|---:|---:|---:|---:|---:|---:|
| Original 4 | 19 | 18 | 18 | 37 | 2750.20 | 82 |
| Original 8 | 19 | 19 | 18 | 37 | 2752.70 | 371 |
| Neighbors 4 | 20 | 18 | 18 | 37 | 2747.10 | 88 |
| Neighbors 8 | 20 | 20 | 18 | 37 | 2749.60 | 351 |

- **gpt4_f420262d.** Position 368 ranked seventh among original users and eighth with neighbors. Under neighbors 8, replacing position 158 with 368 kept positions 364 and 366 and completed the evidence in session 34. Both contexts dropped pair 109. The selector preferred the incomplete set by 0.02788 net relevance.
- **gpt4_ec93e27f.** Position 125 was missing from the original pool. Neighbor retrieval brought it in at rank seven. Swapping out 197 for 125 kept 133 and 313 and completed the evidence. Positions 125 and 133 share session 10. Both contexts dropped pair 159. The incomplete set won by just 0.00073.

Both complete alternatives fit under the same limits. The diagnostic does not establish that favoring same-session messages will help in general. The neighbors 8 variant changed ten temporal contexts versus A40 and gained no marks. A39 guarded retained 36 marks and A40 retained 37, both at 18 complete.

## Knowledge updates

| Pool and width | Feasible /20 | Selected /20 | Marks /40 | Mean reader tokens | Median packing ms |
|---|---:|---:|---:|---:|---:|
| Original 4 | 20 | 20 | 40 | 2780.10 | 68 |
| Original 8 | 20 | 20 | 40 | 2780.10 | 130 |
| Neighbors 4 | 20 | 20 | 40 | 2783.80 | 67 |
| Neighbors 8 | 20 | 20 | 40 | 2783.85 | 148 |

A39 and A40 also had all 40 marks. No A42 arm lost a prior mark in either category. These are coverage measurements. We did not test whether a reader correctly chooses the newer fact.

## Controls, cost and verification

- The same 40 histories were used to diagnose A41, so this is a development replay. A42 takes the top four or eight user messages directly to A40’s joint scorer. A40 previously saw up to three A35 proposals, which could include assistant messages. Compare original 4 with original 8 to isolate width. Original 4 used an average of 79 fewer reader tokens on temporal questions and 55 fewer on updates than A40. User-only proposals need separate assistant-recall checks before wider use.
- Each neighbor pool replaced up to a quarter of the original pool tail with unseen pairs one or two pair positions from the leading prior and retrieval results, within session boundaries. Pair count and speaker layouts stayed fixed. Across 1,105 pool slots, 186 changed. Scoring the new user messages took a median 93 ms per temporal history and 108 ms per update, shared by the two neighbor widths. Packing times exclude retrieval, prior scoring and label diagnostics.
- All arms retained the three-message, 800 incoming, 3,200 raw and reader token caps, one whole-pair eviction, highest-ranked prior pair and query-term protections. Search checks the highest net scores first and renders all ties before stopping. Replaying the original A35 proposals reproduced all 40 A40 net policy hashes. The ceiling search maximizes marked evidence independently. All 160 A42 contexts and their mark counts were checked. All 238 tests passed. No production changes or paid calls.

## A43 recommendation

Freeze the neighbors 8 pool. Compare independent message relevance with a score for two nearby messages read together in chronological order, using the existing cross-encoder. Include an inexpensive same-session preference as a separate control. Track whether the two swaps above occur, how many correct contexts regress, and incremental scoring time. Keep the original 4 control. Require an additional temporal completion without losing update coverage or prior marks before fresh validation. Recheck multi-session and assistant evidence, where preferring local context could crowd out other sessions or replies.

## Reproduction

Run from the repository root using the A41 caches and local model.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe -m experiments.evidence_selection.WiderProposals
venv/Scripts/python.exe -m experiments.evidence_selection.WiderProposalsAudit
venv/Scripts/python.exe -m experiments.evidence_selection.WiderProposalsMisses
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Settings](freeze.json) · [Summary](summary.csv) · [Diagnostics](diagnostics.csv) · [Cases](cases.csv) · [Marked positions](marks.csv) · [Alternatives](alternatives.csv) · [Paired results](paired.csv) · [Changes](changes.csv)
