# A29 | Keep both speakers eligible

**Keep the new selector experimental.** It recovered the same five of six displaced assistant clues under both phrasings. It missed three other A28 targets. Removing the speaker bonus yielded identical marked evidence, so the bonus gets no credit for the paraphrase improvement.

| Policy | Complete /42 | Prior marks lost | Assistant recovery /21 | Original /6 | Rewritten /6 |
|---|---:|---:|---:|---:|---:|
| Whole pair + keyword | 33 | 2 | 16 | 5 | 5 |
| User first | 35 | 2 | 0 | 0 | 0 |
| Enhanced A27 router | 35 | 2 | 16 | 5 | 3 |
| Joint messages, no bonus | 34 | 3 | 15 | 5 | 5 |
| Joint messages, constant user bonus | 34 | 3 | 8 | 3 | 5 |
| Joint messages, query-dependent bonus | 34 | 3 | 15 | 5 | 5 |
| A28 target | ≥35 | ≤2 | ≥16 | ≥5 | ≥5 |

The last two columns compare matched assistant stress cases. The original six overlap the larger stress cohort. No estimates should be pooled. Ordinary rewrites and their originals were all complete for the soft policy, as were 21/21 ordinary reserve questions.

## What changed

- The soft and neutral variants recovered both A28 paraphrase failures (488d3006 and d596882b). The query-dependent bonus changed 15 of 111 contexts against neutral, with zero differences across 141 annotated mark observations. This experiment cannot isolate the effect of eligibility from switching to individual-message ranking.
- On multi-session question 3a704032, the enhanced router used 207 incoming tokens and retained both clues. All three joint variants spent 658, missed the new clue at position 8 and evicted the prior clue at 167. This accounts for the entire two-mark drop from 60 to 58 on the primary cohort.
- On stress case 89527b6b, the enhanced path recovered the displaced assistant clue. The soft selector chose an assistant message but missed that clue. Favoring the right speaker was insufficient.
- A constant user bonus reduced displaced assistant recovery to 8/21. The preferred speaker should remain eligible to compete without automatically dominating selection.

Mean incoming tokens on the 42 primary cases were 392.48 for soft, 452.05 for neutral and 231.29 for the enhanced router. Mean reader context was 2,730.07, 2,728.48 and 2,696.10 respectively. No answer grading or live latency measurement was performed.

## Design and verification

The [frozen policy](freeze.json) offers every actual member of each candidate pair exactly once, including the user-first and keyword alternatives. It admits up to two messages from distinct pairs. The pinned local cross-encoder ranks individual messages across the pool. Rank r starting at one earns 4 / (1 + (r − 1) / 3). The soft variant adds 0.5 per message matching the preferred speaker. The enhanced A27 pair route prefers assistant messages and its default prefers user messages. The comparison arms give no bonus or always favor the user. Original per-message and token costs, eviction penalties, query-term protection, chronological ordering and 800 incoming / 3,200 total token caps remain in effect.

The audit reused A26 and A28 caches and rescored the relocated pair for stress cases. It reproduced all 222 saved pair-keyword and user-first control contexts across 111 inputs, checked both token limits and recorded 666 policy results. These are development replays. No fresh histories, paid calls or production changes. All 173 offline tests passed.

## A30 proposal

Test pair relevance separately from message choice. Keep the joint candidate list and remove the bonus. Compare individual scoring against a pair-first score where members inherit their parent pair's relevance and individual scores break ties. Cross each with ordinary eviction and a penalty for high incoming cost. Record which pair and member displaced each lost mark. Keep the same targets and require matched controls before fresh validation. This tests whether the expensive multi-session miss and the assistant miss share a ranking cause.

## Reproduce from repository root

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/soft_speaker_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Clue presence](clues.csv) · [Selector](../../../experiments/archive_memory/soft_speaker.py) · [Audit](../../../experiments/archive_memory/soft_speaker_audit.py) · [Tests](../../../tests/test_soft_speaker.py)
