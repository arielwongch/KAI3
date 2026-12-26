# A9 | Does question-based routing preserve useful evidence?

**Keep the paired retriever as the default. Focus A10 on finding and packing multiple clues.** Routing recovered all four earlier LongMemEval lexical wins. It tied lexical search there and finished one question behind semantic ranking on LoCoMo. Even perfect selection among the current outputs would miss the 6,000-token reference on both datasets.

## Complete evidence sets

All 250 development questions ran. Scores below count questions with all annotated messages present among 156 eligible LoCoMo and 42 eligible LongMemEval cases. The reader context limit was 3,200 except for the larger reference.

| Selection policy | LoCoMo | LongMemEval |
|---|---:|---:|
| Original paired retrieval | 103 | 26 |
| Lexical | 103 | 29 |
| Adjacent dialogue | 105 | 25 |
| Semantic | 105 | 25 |
| Reciprocal rank fusion | 103 | 27 |
| Unique exact match, otherwise semantic | 105 | 26 |
| Question wording only | 104 | 29 |
| Combined router | 104 | 29 |
| Retrospective best choice per case | 109 | 30 |
| Pairs at 6,000 | 114 | 36 |

The retrospective ceiling uses labels to choose between keeping the baseline and the three individual routes. It applies only to these frozen outputs. It is unavailable at inference time.

## How the router worked

Start with A8's first feasible whole-pair choices. Use lexical search if its selected candidate uniquely contains a number, date, quoted phrase or multiword name from the question across the merged pool. Strip metadata and speaker labels. Otherwise route quantity and time wording to lexical search, conversational wording to adjacent dialogue, and remaining questions to semantic ranking. The two ablations disable one rule family at a time. Labels enter after routing.

- **LongMemEval.** The router gained four and lost one against baseline (paired p = 0.375). All changes were on multi-message cases, moving coverage from 8/19 to 11/19. Quantity and time cues recovered long-19, long-23 and long-28. The exact rule caught long-29, which wording alone also recovered. No extra gain came from exact matching. Against semantic ranking the router gained four and lost none (p = 0.125).
- **LoCoMo.** The router gained two and lost one against baseline. It recovered two of the six cases recoverable by a different route. On conv-47-11 it chose lexical search when adjacent and semantic search both succeeded. The exact rule never fired. Multi-message coverage stayed at 18/63. Only three annotated questions took the dialogue route.
- **Limits.** These exploratory comparisons reuse development cases. The router averaged 0.42 ms for all three decisions together using cached choices, excluding candidate retrieval, embeddings and packing. This replay made no external calls and measured neither answer accuracy nor end-to-end cost.

## Separate LoCoMo discovery check

Among the 53 incomplete baseline cases, the following counts measure candidate availability before any eviction or token checks. The larger pools were excluded from the routing evaluation.

| Pool | Any missing clue | All missing clues across pool |
|---|---:|---:|
| Original | 19 | 10 |
| Add lexical results through rank 24 | 21 | 12 |
| Extend same-session neighbors to two pairs away | 27 | 12 |
| Both expansions | 29 | 14 |

A single candidate contained all missing clues in only 8 original and 11 expanded cases. Even perfect one-pair selection in the expanded pool could only tie 114/156 with zero regressions. The wider neighborhood added more opportunities than deeper lexical search. Twenty-four misses still lacked any useful candidate.

## A10 proposal

Compare one versus two incoming pairs from the same expanded pool with an unchanged 800-token total replacement allowance and 3,200-token context limit. Prefer complementary question terms and different events, protect existing clues and permit keeping the original. Report discovery, feasible complete sets, actual recoveries and evictions separately. Retain the four lexical recoveries as regression checks. Validate a frozen policy on fresh histories before considering adoption.

## Reproduction

All 66 offline tests passed, including exact matching and route fallback. The audit checked 1,500 control rows against A8. Production defaults are unchanged. Run with A3–A8 local data, tokenizer and caches.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/routing.py
venv/Scripts/python.exe experiments/archive_memory/routing_audit.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Route decisions](decisions.csv) · [Recoverable cases](recoveries.csv) · [Paired comparisons](paired.csv) · [Discovery](discovery.csv) · [All cases](cases.csv) · [Implementation](../../../experiments/archive_memory/routing.py)
