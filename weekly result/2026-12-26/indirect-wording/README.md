# A46 | Does conditional reply routing survive indirect wording?

26 December 2026 · LongMemEval S · 24 paired questions

**Keep A45 experimental.** On the same nine missing assistant replies, conditional recovery fell from 7/9 to 2/9. Always allowing both speakers preserved 7/9. The router was sensitive to who the question addressed, even when that wording gave little information about who had supplied the fact.

## Paired results

Each cell shows original → rewritten. Complete means all marked messages were present. The matched column counts only assistant marks absent from both starting contexts.

| Policy | Ordinary assistant /12 | Displacement test /12 | Matched missing replies /9 | Personal multi-session /12 |
|---|---:|---:|---:|---:|
| Users only | 11 → 11 | 3 → 1 | 0 → 0 | 10 → 8 |
| Always mixed | 11 → 12 | 10 → 10 | 7 → 7 | 10 → 8 |
| Wording only | 11 → 11 | 10 → 1 | 7 → 0 | 10 → 8 |
| Scores only | 11 → 12 | 10 → 10 | 7 → 7 | 10 → 8 |
| A45 conditional | 11 → 11 | 10 → 3 | 7 → 2 | 10 → 8 |

The ordinary and displacement runs share the same 12 assistant histories. Moving the top prior pair into the pool left nine assistant marks absent on the originals and eleven on rewrites. Of the eleven, A45 recovered two and mixed recovered nine. The nine matched cases provide the like-for-like comparison.

## What changed

- **Indirect references.** A45 chose mixed retrieval on all 12 original displacement questions and only three rewrites. All seven lost completions followed switches to user-only. Five of those losses concerned marks missing in both versions. The other two became absent after rebuilding the starting context. All seven remained available under mixed ranking.
- **Personal requests for help.** The original personal questions went to user-only in all 12 cases. Eleven rewrites switched to mixed. All twelve contained a second-person cue, and in eleven the best reply beat the third user. Conditional packing used 2,336 more incoming tokens across the twelve questions, about 195 per question. It retained 22/31 marks. The user-only control retained 23/31 on the rewrites.
- **Ordinary recall concealed a change in failure mode.** On c4f10528 the original pack evicted a required prior message. After rewriting, that assistant message ranked first in the retrieval pool but the user-only path excluded it. Mixed recovered it.

### Separating routing from retrieval and packing

| A45 complete /12 | Original | Original packs, new route | New packs, original route | Full rewrite |
|---|---:|---:|---:|---:|
| Assistant, ordinary | 11 | 11 | 11 | 11 |
| Assistant, displaced | 10 | 5 | 10 | 3 |
| Personal facts | 10 | 10 | 8 | 8 |

The original route on rebuilt assistant packs preserved 10/12. Applying the new route to original packs lowered coverage to 5/12. Retrieval and routing interact, so the size of the route effect depends on which packs are held fixed.

Both personal losses persisted under both fixed controls. On 8e91e7d9, position 197 was outside the pool and 225 was evicted under A45. On 91b15a6e, position 312 made the shortlist but missed the final pack. Routing alone cannot repair these cases.

## Methods and limits

We verified A45’s frozen fingerprint. Within each group we used the first 12 IDs by a fixed SHA-256 order, excluding the six assistant questions rewritten in A28. These are new manually written formulations of previously evaluated histories. The assistant rewrites refer indirectly to prior content, while the personal rewrites ask for help. This is a targeted stress test, not an estimate of natural phrasing frequency. Some rewrites can change emphasis or make the reference more ambiguous. The underlying history, marked turns and reference answers stayed fixed.

We rebuilt retrieval, individual relevance, prior scoring and context packing locally for all 24 rewrites. All 180 rewritten outputs passed the three-message, 800 incoming, one-eviction and 3,200 raw and reader token checks. The paired audit compared each route with both fixed controls and checked marked positions against the saved originals. All 260 tests passed. No answer grading, external reader calls or production changes.

## A47 recommendation

Test a fixed eight-candidate shortlist with both speakers eligible and a soft preference for user evidence. Compare independent mixed ranking with a small user-score bonus and a rank-based alternative. Keep generic second-person wording out of the decision. Require at least 7/9 matched replies under both formulations. Recheck A45’s 48/64 multi-session and 18/21 assistant targets plus temporal and update coverage before advancing. Treat the personal retrieval misses separately. Always mixed is a robustness control here because it previously dropped three multi-session completions in A44. Reserve unused formulations for validation.

## Reproduction

Run from the repository root with the A45 artifacts, local model and benchmark caches. The first command reuses validated per-question scores when available.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/indirect_wording.py
venv/Scripts/python.exe experiments/archive_memory/indirect_wording_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Rewrites](rewrites.json) · [Freeze](freeze.json) · [Summary](summary.csv) · [Paired comparisons](paired.csv) · [Stress counts](stress.csv) · [Aligned replies](aligned.csv) · [Cases](cases.csv) · [Marks](marks.csv) · [Routes](routes.csv)
