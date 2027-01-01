# A52 | Can lexical discovery repair candidate gaps?

28 December 2026 · LongMemEval S · 64 reused multi-session questions

**Keep mixed ranking.** Searching the full history proposed 247 extra messages without finding any of the 13 marks missing from the original candidate pools. A wider lexical search alone could reach just one of them. The next useful question is how to recognize indirect evidence inside an already retrieved session.

| Eight-message shortlist | Complete /64 | Wins / losses | Marks /173 | Available /64 | Feasible /64 | Changed lists / packs |
|---|---:|---:|---:|---:|---:|---:|
| A47 mixed | 45 | — | 135 | 50 | 49 | — |
| Compete | 45 | 0 / 0 | 135 | 50 | 49 | 7 / 2 |
| Reserve | 44 | 0 / 1 | 134 | 47 | 47 | 63 / 16 |
| In-pool | 44 | 0 / 1 | 134 | 47 | 47 | 63 / 17 |

Available means that the union of prior messages and shortlist covers every marked turn. Feasible means that an exhaustive, label-aware packing search can retain all of them within the original restrictions. Complete measures the actual packer's result. All wins and losses compare with mixed.

## Where the policy failed

- **Nine pool misses.** None became complete. The [post-hoc rank audit](depth.csv) found that all 13 absent turns were user messages. Twelve shared zero content terms with the question under A5's tokenizer, which includes the timestamp. The sole lexical match ranked seventh among unseen messages. Reaching it alone would not guarantee an additional completion.
- **Five shortlist misses and one slot limit.** None became complete under any variant. The in-pool rule admitted one previously excluded mark on a different case, `9d25d4e0`, which also lacked a pool mark. It failed to reach the final context.
- **Four feasible selection misses.** None improved. All 45 previous successes survived under competition. Both reservation rules dropped position 153 on `81507db6` before packing and lost that question. This explains the negative result even when the new candidates themselves were not chosen.

## Design and next test

The original [protocol](protocol.md) was written on 27 December and carried forward unchanged. A5 lexical retrieval scored individual messages across the full history. We took up to four hits outside the original pool and prior, then scored those messages using the same local MiniLM cross-encoder. Compete merges those scores with the original list and retains the top eight. Reserve keeps the top six and prioritizes the two best new candidates. In-pool uses two lexical hits below the original top eight. Both reservation variants backfill if needed. A full-history scan here isolates discovery, without counting index construction or production serving costs. It averaged 125 ms per question for lexical retrieval plus 1,120 ms for new CPU scores under concurrent load.

Twelve missing turns were from sessions already represented by the prior or pool. Six had another lexical hit within two message positions in the same session. Four had no other lexical hit in their session. **Next, compare contextual retrieval keys against standalone message text.** Include the nearest exchange or a session description only in the search key, return the original user turn, and keep the eight slots. Check candidate discovery independently of packing. Preserve all previously complete cases. A52 is a development replay of evidence coverage with no answer grading.

## Verification and reproduction

All 64 baseline context hashes and all A48 miss ceilings matched. The independent check reconciled 256 packs and 24 summary groups against saved positions. Six new tests and ten earlier tests passed. Run from the repository root with the A38 and A39 caches, A47 and A48 results, local tokenizer and pinned model.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.retrieval.LexicalDiscovery
venv/Scripts/python.exe -m experiments.retrieval.LexicalDepth
venv/Scripts/python.exe -m experiments.retrieval.CheckLexicalDiscovery
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_a52_discovery test_packing_ceiling test_soft_shortlist
~~~

[Summary](summary.csv) · [All contexts](cases.csv) · [A48 failure diagnoses](../../2026-12-26/packing-ceiling/README.md) · [Code](../../../experiments/retrieval/LexicalDiscovery.py)
