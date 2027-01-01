# Round 11 | Where did the missing evidence go?

**Keep the 3,200-token control. Test both neighbors of the eight strongest units without a temporal gate.** The frozen fusion ranking contains all 117 marked turns. The temporal predecessor pool from earlier rounds can reach only **one of the 31 misses**. Even perfect matching inside that pool could complete only one additional set.

## Where coverage breaks

The fixed packer completed 58/80 sets with 86/117 marks on the same LoCoMo inputs as [round 10](../semantic/README.md). All 31 missing (question, turn) pairs map to ranked units. Six were skipped before the last accepted unit, and 25 ranked below it. Missing ranks span 27–293. The packer checks whole units in rank order against remaining space. A tiny late unit may fit after many larger units fail, so the six skips do not establish six packing bugs. [Misses by rank and unit size](misses.csv)

The actual 6,000-token control reaches 95 marks and 62 complete sets. Under the original cap, promoting known marked units from the full ranking fits all 117 marks and completes all 80 sets. That check preserves the top eight units and every recorded D7a citation, displacing 74 unmarked turns across the cohort. Unmarked turns can still matter. This establishes capacity for the annotations only. No new reader answers were generated.

## How far to search

Every candidate pool includes the fixed context. The middle columns measure availability before repacking. The right columns use labels to prioritize marked units inside each pool, protect anchors and reviewed citations, then refill from the original ranking. No baseline marks were lost.

| Extras offered | Mean total units per question | Marks available /117 | Sets available /80 | Marks packed /117 | Sets packed /80 |
|---|---:|---:|---:|---:|---:|
| None | 27.2 | 86 | 58 | 86 | 58 |
| Temporal predecessors of top 8 | 28.1 | 87 | 59 | 87 | 59 |
| Both neighbors of top 8 | 36.5 | 99 | 67 | 99 | 67 |
| Both neighbors of all packed units | 61.7 | 103 | 68 | 104 | 69 |
| First 32 | 32.7 | 92 | 60 | 92 | 60 |
| First 64 | 64.2 | 98 | 64 | 98 | 64 |
| First 128 | 128.1 | 110 | 75 | 110 | 75 |
| First 256 | 245.0 | 116 | 79 | 116 | 79 |
| Full ranking | 301.1 | 117 | 80 | 117 | 80 |

The extra packed mark for all neighbors comes from ordinary refill on `conv-44-31`. Promoting the rank-293 unit changed the space left for the cheaper rank-131 unit. Count only 68 sets as directly available in that pool. [Totals](summary.csv) and [per-question rows](cases.csv) separate the two measures.

## Decision and next check

The small neighborhood offers nine potential set completions for 9.35 extra units per question. Searching the first 64 offers six for 37 extra units. Compare these pools at an equal number of scored additions using a question-to-neighbor scorer with a no-change option. Evaluate paired gains, lost marks, D7a citation losses, time and total tokens. Keep the temporal predecessor arm as a control. Check transfer on independent questions before changing defaults. This development replay uses labels and a previously examined sample, so these counts cannot predict reader accuracy.

## Offline reproduction

The [runner](../../../experiments/packing/CandidateAvailability.py) checks the local D4 and D5 caches, tokenizer, fixed and wide rendered inputs, and round 10 fixed hashes. The [protocol](protocol.md) sets out the diagnostic. All 16 focused tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m experiments.packing.CandidateAvailability
venv/Scripts/python.exe -m unittest test_candidate_availability test_qualifier_replay test_targeted_qualifier test_semantic_event
~~~
