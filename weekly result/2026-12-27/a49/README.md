# A49 | Can prioritizing the top three user messages repair A48 misses?

27 December 2026 · LongMemEval S

**Keep mixed ranking.** Without protection, prioritizing the three strongest user candidates reached the fixed-eviction ceiling of 47/64 multi-session contexts but lost 14 previously recovered replies. Protecting highly ranked assistant replies preserved recall and eliminated both multi-session gains. All three variants lost one knowledge update.

| Policy | Multi-session /64 | Updates /20 | Missing replies /21 | Indirect missing replies /11 | Same replies original → indirect /9 | Earlier rewrites /6 | Personal rewrites /12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mixed | 45 | 20 | 18 | 9 | 7 → 7 | 6 | 8 |
| Users | 47 | 19 | 4 | 4 | 2 → 3 | 0 | 9 |
| Protected | 45 | 19 | 18 | 9 | 7 → 7 | 6 | 9 |
| Strict | 45 | 19 | 18 | 9 | 7 → 7 | 6 | 9 |

Reply columns count marked assistant messages missing from the starting context. Other columns require all marked evidence. All policies kept 18/20 temporal and 29/30 ordinary assistant completions. Users dropped indirect ordinary coverage from 12/12 to 11/12. Both guarded policies held 12/12.

## Why the trade-off occurred

- Both multi-session wins depended on dropping a guarded reply in the chosen solution. Users added required positions 307 on `a08a253f` and 103 on `bc149d6b`, dropping positions 38 and 5 respectively. Both protected variants kept the baseline packs on those questions. Users retained 138/173 multi-session marks compared with 135/173 for all other methods.
- On update `7401057b`, all three policies traded the highest-ranked user message at position 280 for two lower-ranked users at positions 99 and 107. Maximizing the count rewarded an exchange that erased a required update.
- All variants recovered position 312 on personal rewrite `91b15a6e`, the only feasible extra completion in that group. The protected policy saved 605 incoming tokens across these 12 questions. These are small changes on known histories.

**A50 recommendation.** Test a separate veto on evicting a pair containing a high-relevance message, allowing fewer additions or no change. Hold mixed scoring fixed. Check both A48 prior-loss cases and `7401057b`, and require no assistant retrieval losses. More work on incoming message counts alone has little support here.

## Experiment

A49 replays [A47](../../2026-12-26/soft-shortlist/README.md) mixed ranking on 206 LongMemEval S inputs. The eight candidates, prior context and exact eviction decision stay fixed, including no eviction. [A48](../../2026-12-26/packing-ceiling/README.md) found only two more multi-session completions possible under that restriction. The histories overlap across groups, so read each separately.

- **Mixed** maximizes net relevance. All 206 context hashes matched A47.
- **Users** maximizes how many of the three highest-ranked user messages fit, then breaks ties by the original net relevance and reader length.
- **Protected** is the primary variant. It adds a requirement to keep any already packed assistant replies ranked first or second overall.
- **Strict** instead protects any already packed replies ranked first or second among assistant candidates.

Every policy preserves the original query-term coverage, chronology, three incoming slots, 800 incoming tokens and 3,200 tokens each for raw and reader context. The decision sees neither labels nor question category. The audit uses cached local scores and a local tokenizer. No external reader calls or answer grading. This is a development replay of marked evidence retention.

## Reproduction

From the repository root with A47 caches available, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe -m experiments.evidence_selection.IncomingCoverage
venv/Scripts/python.exe -m experiments.evidence_selection.CheckIncomingCoverage
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_a49_incoming test_packing_ceiling test_soft_shortlist
~~~

[Summary](summary.csv) · [All cases and positions](cases.csv) · [Selection and audit](../../../experiments/evidence_selection/IncomingCoverage.py) · [Independent checks](../../../experiments/evidence_selection/CheckIncomingCoverage.py)

Token and message counts in the summary are group totals. The independent check reconstructed all 824 evidence sets using A47 positions and checked gains against A48. All 15 focused tests passed.
