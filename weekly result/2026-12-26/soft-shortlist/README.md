# A47 | Can a soft speaker preference preserve evidence across phrasings?

26 December 2026 · LongMemEval S · 206 input variants

**Keep mixed ranking as the comparison baseline. No new policy met all targets.** The primary score bonus left multi-session coverage at 45/64 against a target of 48. The stronger rank preference gained one completion but lost five displaced replies. Changing only the shortlist produced no completion gains or losses in any group.

## Results

A completion means the packed context contains every marked message for a question. Reply columns count individual assistant messages absent from the starting context. The matched columns follow the same nine missing messages before and after rewriting. The full indirect column includes two additional messages that became absent on rewriting.

| Policy | Multi-session /64 | Original missing replies /21 | Matched original → indirect /9 | All indirect missing replies /11 | Earlier rewrites /6 | Personal rewrites /12 |
|---|---:|---:|---:|---:|---:|---:|
| Mixed | 45 | 18 | 7 → 7 | 9 | 6 | 8 |
| Bonus, shortlist only | 45 | 18 | 7 → 7 | 9 | 6 | 8 |
| **Bonus, both stages** | **45** | **18** | **7 → 7** | **8** | **6** | **9** |
| Rank, shortlist only | 45 | 18 | 7 → 7 | 9 | 6 | 8 |
| Rank, both stages | 46 | 13 | 7 → 3 | 5 | 4 | 8 |

All five policies completed 18/20 temporal, 20/20 update, 29/30 ordinary assistant and 12/12 indirect ordinary cases. No policy lost an ordinary completion relative to mixed. A45 conditional reached 48/64 and 18/21, but A46 showed its matched recovery falling from 7/9 to 2/9. None of these comparisons supports replacing the baseline.

## Where evidence was lost

- **Shortlist changes had limited impact.** The bonus reduced assistant candidates from 299 to 240 across 64 multi-session questions. With original packing scores restored, seven contexts changed and one extra marked message survived. No additional question had all its evidence.
- **The bonus traded one rewrite gain for one loss in a different group.** On personal rewrite `91b15a6e`, the packer included a required user message (position 312, seventh overall). On indirect displacement case `c4f10528`, it dropped a required reply (position 423, third overall). Both had reached the shortlist. The matched nine alone would have concealed that loss.
- **Reassigning scores hurt highly ranked replies.** All five original reply losses and all four indirect losses under the full rank preference had ranked first or second overall. All made the shortlist and lost during packing. The shortlist-only rank control kept them. Changing scores by rank can reverse even a large relevance gap.
- **The three original multi-session failures have two causes.** The missing users in `a08a253f` and `bc149d6b` ranked fifth and seventh overall, second and third among users. Both were offered. Only the full rank preference fixed the first. In `d6062bb9`, every policy evicted the pair containing required position 201. Shortlisting more user candidates cannot directly protect that prior message.

## A48 recommendation

Keep the mixed eight and raw scores fixed. First measure whether a feasible pack can keep every required message on each failed case under the same budgets. Use marks only for this offline diagnostic. For feasible misses, compare two changes independently and together.

1. Reward covering distinct high-ranked user messages while preserving the raw scores of the top two replies. Track which incoming messages get displaced.
2. Charge for evicting a pair using its strongest individual message as well as its pair score. Score these messages locally if needed. Track losses of previously retained evidence.

Require 48/64 multi-session, 18/21 original and 9/11 indirect missing replies, 7/9 matched in each wording, 6/6 earlier rewrites, unchanged temporal and update coverage and no ordinary regression. Check individual wins and losses before testing a passing design on unused formulations.

## How the comparison works

Each policy gets eight candidates from the same pool. Mixed ranks individual messages by relevance. The primary policy adds 0.5 to each incoming user message's raw relevance score. The rank alternative lets user messages pass replies up to two positions ahead, then assigns the original sorted scores in the new order. Both keep assistant messages eligible. Neither uses a wording trigger.

For each preference, the `_list` control restores the original scores after forming the shortlist. Comparing it with mixed isolates shortlist membership. Comparing it with the full preference isolates the effect of scoring the same eight candidates during packing. The score of an existing pair stays unchanged. The packer can add up to three messages and remove at most one pair, with the leading pair protected. It checks chronological order, 800 incoming tokens and 3,200 tokens each for raw and reader context. Labels enter after packing.

We replayed 206 input variants with five policies using cached local scores. Mixed reproduced the saved results for every input. The user-only and conditional rows in the summary come from [A45](../conditional-reply/README.md) and [A46](../indirect-wording/README.md). The original and rewritten questions reuse histories. Ordinary and stress runs also share questions, with the top prior pair moved back into the candidate pool for stress. Keep these groups separate. This is a development evaluation of marked evidence coverage. Answer quality and performance on unseen histories remain open.

## Reproduction

From the repository root with the A45 and A46 caches and local tokenizer available, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe -m experiments.evidence_selection.SoftShortlistAudit
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_soft_shortlist test_indirect_wording test_conditional_reply test_speaker_shortlists test_contextual_pairs test_wider_proposals test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Freeze](freeze.json) · [Targets](gates.csv) · [Summary](summary.csv) · [Paired comparisons](paired.csv) · [Changes](changes.csv) · [Matched replies](matched.csv) · [Cases](cases.csv) · [Marks](marks.csv)

All 265 tests passed. All 1,030 reconstructed contexts passed the packing checks. We independently reconciled 1,865 marked-message rows with case totals. No paid API calls or production changes.
