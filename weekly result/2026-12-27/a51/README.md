# A51 | Should each message affect the cost of removing a pair?

27 December 2026 · LongMemEval S · 206 input variants

**Keep mixed ranking.** Protecting the highest relevance score among a pair and its members saved one prior mark but lost one incoming mark. Its single multi-session win was offset by one loss. All three methods failed the predefined criteria.

| Cost | Multi-session /64 | Wins / losses | Marks /173 | Prior marks lost | Incoming recovered | Updates /20 | Missing replies /21 | Indirect missing /11 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mixed | 45 | 0 / 0 | 135 | 3 | 46 | 20 | 18 | 9 |
| [A50](../a50/README.md) per message | 45 | 2 / 2 | 135 | 2 | 45 | 19 | 18 | 8 |
| **Protected** | **45** | **1 / 1** | **135** | **2** | **45** | **20** | **18** | **9** |
| Peak | 44 | 1 / 2 | 134 | 2 | 44 | 20 | 18 | 9 |
| Sum | 44 | 1 / 2 | 135 | 1 | 44 | 19 | 18 | 9 |

Wins and losses compare multi-session completions to mixed. Protected changed seven multi-session contexts. All A51 arms retained 18/20 temporal, 29/30 ordinary assistant, 12/12 indirect ordinary, 6/6 earlier rewrites and 8/12 indirect personal completions. No A51 arm lost a previously recovered displaced reply.

## Why the changes canceled out

- On `d6062bb9`, the pair at positions 201–202 scored 0.176 but a member reached 0.287. Protected kept required position 201, removed positions 25–26 and added only 205. This repaired one of the two [A48 joint misses](../../2026-12-26/packing-ceiling/README.md).
- On the other joint miss, `gpt4_d12ceb0e`, neither member scored above 0.041. Even the sum policy discarded required position 279.
- On `gpt4_5501fe77`, a member of an unmarked pair scored 0.979 against 0.461 for the pair. Protected preserved it and removed positions 90–91 instead. Only 452 entered the replacement pack, losing required 460. A high message score can protect a distractor as easily as a clue.
- Sum protected the most existing multi-session marks but prevented two incoming recoveries and missed update 247 on `0977f2af`.

Across all variants the extra CPU pass scored 2,084 messages in 2,424 windows. Mean wall time was 2.17 seconds per input under concurrent benchmark load, excluding model startup and packing. This is a cost observation on the shared machine. Baseline input scores came from caches.

## Next decision

Pause changes to eviction cost. [A48](../../2026-12-26/packing-ceiling/README.md) found 14 multi-session misses with required evidence outside the pool or top eight. Compare a narrow same-session expansion with unchanged retrieval under the same budgets. Check whether new marks reach the reader and which previously complete contexts regress. Use fresh histories for confirmation.

## How the test works

The [frozen protocol](protocol.md) compares four ways of pricing an eviction. The baseline charges the pair's relevance once. Protected uses the maximum of the pair and either individual message. Peak uses only the strongest message. Sum adds individual relevance scores. The protected rule can only increase a pair's removal cost. Peak can discount a pair that makes more sense together. Sum can reward duplicate evidence.

We used the CPU-only MiniLM cross-encoder from [A12](../../../experiments/archive_memory/encode_candidates.py) on each member of prior pairs appearing in at least one candidate eviction. We transformed each logit with the same scaled sigmoid as the incoming scores. Scores were computed once and shared by the three experimental variants. Incoming rankings, scores and the eight-candidate shortlist were unchanged. The optimizer kept the leading pair and query-term coverage, allowed up to three additions and one pair eviction, and enforced 800 incoming and 3,200 raw and reader tokens. It could make no change. The policies saw no evidence labels.

This is a development replay. Several groups share histories, so compare policies within a row. Completeness requires every annotated message. Reply recovery counts individual missing assistant messages in the two displacement tests. These outcomes do not measure answer accuracy.

## Reproduction

From the repository root with the A47 caches, A48 and A50 reports, local tokenizer and MiniLM weights, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:CUDA_VISIBLE_DEVICES='-1'
$env:OMP_NUM_THREADS='3'
venv/Scripts/python.exe experiments/archive_memory/a51_eviction.py
venv/Scripts/python.exe experiments/archive_memory/a51_check.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_a51_eviction test_a50_eviction test_a49_incoming test_packing_ceiling test_soft_shortlist
~~~

[Summary](summary.csv) · [Cases and scores](cases.csv) · [Policy](../../../experiments/archive_memory/a51_eviction.py) · [Independent checks](../../../experiments/archive_memory/a51_check.py)

All 206 mixed context hashes matched A47. Independent reconstruction verified 824 contexts and 36 summary rows. All 27 focused tests passed. No paid calls or production edits.
