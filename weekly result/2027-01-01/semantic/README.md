# Round 10 | Can event similarity recover paraphrases?

**Keep fixed 3,200.** All five policies recovered the same 86 of 117 marked turns and completed the same 58 of 80 evidence sets. Every listed D7a citation in the 23 reviewed inputs survived. The [advancement rule](protocol.md) required a paired improvement over both controls.

| Policy | Promotions | Changed inputs vs fixed | Added / displaced turns vs fixed | Temporal exchanges / 109 | Dialogue tokens |
|---|---:|---:|---:|---:|---:|
| Fixed | 0 | 0 | 0 / 0 | 36 | 253,537 |
| Round 9 overlap | 12 | 9 | 30 / 34 | 47 | 253,505 |
| Overlap with tense | 9 | 6 | 22 / 23 | 44 | 253,531 |
| Semantic | 10 | 9 | 26 / 29 | 46 | 253,532 |
| Semantic with tense | 7 | 6 | 20 / 20 | 43 | 253,538 |

Compared with overlap, semantic with tense changed seven inputs, adding 23 turns and displacing 19. The [400 paired records](cases.csv) list every turn added or displaced against both controls, marked subsets, citation losses, hashes and token counts. Unmarked turns can still contain useful clues. No answers were generated.

## Why the charity question still fails

In `conv-43-174`, the genuine benefit game at D28:10 scored 0.178 and the charity aspiration at D6:14 scored 0.169. Both fell below 0.30. The tense screen independently rejected both. John began with “I'll let you know” before describing the game he held last week. A future marker anywhere in either turn vetoes the whole exchange. A follow-up could score individual clauses and apply tense only to the matching clause, then test on fresh histories.

The [42 boundary decisions](boundaries.csv) cover exchanges passing the shared question, temporal and childhood gates, including predecessors already visible. Cosine uses the better of the two turn bodies. The tense screen uses surface patterns, including an English -ed suffix, and can misread mixed tenses. This is a development replay informed by prior failures.

## Offline reproduction

The replay checked all 80 saved round 9 rows, D5 bindings and both control input hashes. It uses the local D4/D5 caches, LoCoMo, pinned tokenizer and cached MiniLM revision in the protocol. The eight anchors, two reservation slots, original ranking pool and whole-pair token limit are shared. Eleven tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.packing.SemanticEvent
venv/Scripts/python.exe -m unittest test_semantic_event test_targeted_qualifier test_qualifier_replay
~~~
