# Round 9 | When does the preceding turn help?

**Keep fixed 3,200.** Filtering by time and topic preserved every marked turn in the fixed inputs and restored 12 matching exchanges. It completed no additional evidence set. The [prespecified rule](protocol.md) required an improvement over both controls without paired losses.

| Measure | Fixed | Round 8 blanket | Targeted |
|---|---:|---:|---:|
| Complete sets / 80 | 58 | 58 | 58 |
| Marked turns / 117 | 86 | 86 | 86 |
| Temporal boundaries / 109 | 36 | 103 | 47 |
| Boundaries matching filter / 22 | 10 | 22 | 22 |
| Changed inputs vs fixed | 0 | 69 | 9 |
| Dialogue tokens | 253,537 | 253,382 | 253,505 |

Targeted promoted 12 predecessors. Compared with fixed, it added 30 turns and displaced 34, all unmarked. Compared with blanket, it changed 66 inputs, adding 280 turns and displacing 259. Exactly two marked turns changed, each reversing completeness.

- **Gain over blanket** in `conv-30-49`. Gina's question asks how customers should feel in her store. With no time request, the filter skipped an internship interview and preserved D3:6.
- **Loss against blanket** in `conv-43-174`. John called his charity event a benefit basketball game. Neither D28:10 nor the reply shared a topic word with the question. The rule promoted D6:14 instead. A childhood dream supplied a time cue and the reply mentioned charity as a future goal. That exchange passes the filter despite missing the requested event.

All 80 [round 8 rows](../../2026-12-31/qualifiers/cases.csv) reproduced, including D4 rankings, token counts and input hashes. The replay checked D5 bindings. Each arm packed whole pairs under the same 3,200 dialogue token cap. [Paired rows](cases.csv) report target changes relative to each control. All listed D7a citations survived across the 23 reviewed fixed inputs. No new answers or judgments exist from this replay. Filter matches measure a heuristic, and these development histories were already examined. A future independent test should distinguish completed events from aspirations and allow paraphrases such as benefit and charity.

## Offline replay

Use the local D4 and D5 caches, LoCoMo and pinned tokenizer. All seven tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m experiments.packing.TargetedQualifier
venv/Scripts/python.exe -m unittest test_targeted_qualifier test_qualifier_replay
~~~
