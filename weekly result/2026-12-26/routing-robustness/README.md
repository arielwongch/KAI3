# A28 | Does speaker routing survive paraphrasing?

**Keep both A27 routers experimental.** The enhanced rule recovered 5/6 displaced assistant clues on the original wording and 3/6 after a rewrite. The whole-pair keyword control recovered 5/6 under both wordings. Forcing the original route on the rewritten queries restored both losses.

## Matched retrieval

We took the first six personal and first six assistant questions in A26's frozen order. Each has one marked message. We wrote one paraphrase per question, froze both router versions and decisions, then rebuilt retrieval, scoring and packing for all 12 rewrites from the original histories. We replayed the saved A26 controls for the original wording. Each run used the same 3,200-token context, 800 incoming tokens and two slots.

All four policies finished 12/12 complete before and after rewriting. Every original and rewritten starting context already contained the mark. Both routers switched paths on 3/12 questions. Ordinary completeness alone concealed these changes.

For the six assistant cases, we repeated A26's exploratory intervention on each wording, moving its highest-ranked starting pair into the candidate pool. All six marks were absent from both starting contexts after displacement, so the recovery denominator is identical.

| Stress recovery | Original | Rewrite with original route | Rewrite with new route |
|---|---:|---:|---:|
| Whole pair + keyword | 5/6 | 5/6 | 5/6 |
| User first | 0/6 | 0/6 | 0/6 |
| Original A27 router | 5/6 | 5/6 | 2/6 |
| Enhanced A27 router | 5/6 | 5/6 | 3/6 |

The middle column uses the newly ranked contexts and only fixes which policy supplies the result. The final column recomputes that choice. The route changes explain all three original-router losses and both enhanced-router losses on this sample.

- **488d3006 and d596882b.** Indirect wording about a trail pick and a restaurant recommendation caused both routers to select user-first. That path could not recover the assistant statements.
- **8aef76bc.** The enhanced rule recognized a reference to an earlier discussion about sealant and recovered the mark. The original router switched away.
- **75499fd8.** A previous-conversation cue sent a personal dog-breed question to the pair path under the enhanced rule. The original mark was already present.

## Separate wording checks

We wrote 24 pairs of prompts (48 total). For personal facts and new advice using personal information, the intended policy was user-first. For recall of an assistant reply it was the pair path. These are design expectations, not graded answers. A flip means the two phrasings selected different paths.

| Intent | Original correct | Enhanced correct | Original flips | Enhanced flips |
|---|---:|---:|---:|---:|
| Personal facts | 10/12 | 9/12 | 2/6 | 3/6 |
| Assistant recall | 8/12 | 10/12 | 4/6 | 2/6 |
| New personalized advice | 5/8 | 5/8 | 3/4 | 3/4 |
| Mixed speaker | — | — | 1/4 | 1/4 |
| Ambiguous | — | — | 0/4 | 2/4 |

On the 32 single-target prompts the enhanced rule improved from 23 to 24 correct. Phrases such as “your advice” can request a new recommendation. The binary router has no explicit way to request both sources or express uncertainty. Mixed and ambiguous prompts therefore have no correctness score. These hand-written probes and small, previously studied histories are diagnostic. They do not estimate live accuracy or the frequency of assistant displacement. No paid calls, reader grading or production changes. All 169 offline tests passed.

## A29 proposal

Test one candidate list containing both the user-first and keyword choices for each pair. Deduplicate identical messages. Score messages with the cached cross-encoder and use speaker preference as a soft bonus, leaving the alternate speaker eligible. Keep two slots and the same budgets. Compare against both fixed controls and the enhanced router. Track which source is offered, which survives packing, evictions and token cost.

Require at least 35/42 complete primary sets with no more than two prior marks lost, 16/21 displaced assistant recoveries on A26 and 5/6 on both A28 phrasings. Use these as development checks. Validate separately on unseen wording before promotion.

## Reproduce

The build command reuses a matching cache. The audit checks the frozen router versions and decisions. A26 and A27 data and the local models are required.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/paraphrase_transfer.py
venv/Scripts/python.exe experiments/archive_memory/paraphrase_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Retrieval summary](summary.csv) · [Per-question attribution](cases.csv) · [Rewrites](rewrites.json) · [Freeze](freeze.json) · [Prompt pairs](probes.json) · [Probe decisions](probe-results.csv) · [Builder](../../../experiments/archive_memory/paraphrase_transfer.py) · [Audit](../../../experiments/archive_memory/paraphrase_audit.py) · [Tests](../../../tests/test_paraphrase_audit.py)
