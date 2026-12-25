# A35 | How much does one more message buy?

26 December 2026 · Offline LongMemEval and adapted SGD development replay

**Keep three slots as the next experimental control.** It completed one more multi-session question and recovered one displaced primary clue. The fourth slot added 9 messages on multi and 11 on primary beyond three slots, with no extra marked evidence. Leave production unchanged.

## What we tested

Replayed 203 input variants and matched all saved A34 pool_reply context hashes and key metrics. Groups overlap. These are development comparisons, including deliberate relocations and rewrites. No paid calls or answer grading. Complete means all annotated messages are present. Additional text could distract a reader even when evidence coverage improves.

The selector keeps the entire A34 context, including both selected incoming messages when present. Restore first tries user messages that user_first selected and A34 dropped. Three and four then fill spare slots in descending cached score order among the four highest ranked pool users, skipping failed attempts. No labels enter selection. Every context was checked for chronological order, no extra evictions, at most 800 incoming tokens including per-message overhead, and at most 3,200 tokens in both raw and reader formats.

| Policy | Multi complete /20 | Marks /60 | Mean reader tokens | Primary complete /42 | Marks /72 | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| A34 | 12 | 40 | 2773 | 35 | 58 | 2790 |
| Restore only | 12 | 40 | 2781 | 35 | 59 | 2795 |
| Three | 13 | 41 | 2823 | 35 | 59 | 2842 |
| Four | 13 | 41 | 2858 | 35 | 59 | 2862 |

All variants passed the A34 checks. Three retained 17/21 displaced assistant clues, 6/6 on each matched wording, 24/24 SGD links and 20/24 targeted recoveries. Prior marked losses held at two in each main group. The third slot changed 14/20 multi contexts and 30/42 primary contexts for just one additional mark per group. Unmarked additions may still be useful, but the reader cost warrants testing.

## Where the headroom comes from

Each cell shows complete questions and marked messages retained. The flexible ceiling selects marked incoming messages with labels and verifies a feasible context by dropping whole unmarked prior pairs. It relaxes rank and query term constraints. The fixed diagnostic exhaustively tries missing marked user messages on top of A34 without changing its choices. Neither is deployable.

| Diagnostic | Two slots | Three slots | Four slots |
|---|---:|---:|---:|
| Multi flexible | 14 / 48 | 15 / 51 | 16 / 53 |
| Multi fixed | 12 / 40 | 14 / 43 | 14 / 44 |
| Primary flexible | 38 / 65 | 38 / 66 | 38 / 66 |
| Primary fixed | 35 / 58 | 35 / 59 | 35 / 59 |

- Three completed gpt4_2ba83207. On d851d5ba, position 399 fits alone alongside A34, but the selector took unmarked position 405 first. Adding 399 afterward exceeded the raw context cap. Ranking explains one missed completion even with three slots.
- Of five multi questions needing more than two incoming clues, only d851d5ba and 28dc39ac have every clue in the pool. The latter needs four marked additions costing 414 tokens. A34 already spent one slot on an unmarked message, and its fixed context rejected positions 18 and 304 on raw size. The other three questions lack one to three clues in the pool.
- On primary, restoring afdc33df position 77 cost 777 incoming tokens in total and yielded two of three marks. Restoring gpt4_f2262a51 position 64 required 802. A spare slot alone cannot recover it under the cap.

## A36

Compare three slots against a selector that scores feasible third messages for new query terms and session diversity alongside relevance. Include an abstain option to save tokens. Freeze weights before replay, keep A34 locked and compare complete questions, missed marks and reader tokens. Inspect whether position 399 beats 405 without sacrificing gpt4_2ba83207. Require at least 13/20 multi, 35/42 primary, 59 primary marks and unchanged assistant checks. Validate any improvement on fresh data before promotion. Separately test replacing an unmarked incumbent using label-free joint selection for cases like 28dc39ac.

## Artifacts and reproduction

[Summary](summary.csv) · [Cases](cases.csv) · [Attempts](decisions.csv) · [Flexible ceiling](ceiling.csv) · [Fixed diagnostic](fixed.csv) · [Frozen selector fingerprint and thresholds](freeze.json)

Run from the repository root with existing local benchmark and model caches. All 198 tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/slot_ceiling.py
venv/Scripts/python.exe experiments/archive_memory/adaptive_slots_audit.py
venv/Scripts/python.exe experiments/archive_memory/fixed_slot_ceiling.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

