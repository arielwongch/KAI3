# A21 | What can eviction alone fix?

**Keep the A17 eviction rule.** Protecting the last original source of every matched query term changed two contexts and saved zero annotated messages. Even perfect retention could complete only one additional evidence set with these 84 incoming messages fixed.

| Method | Complete /42 | Marks /70 | Prior marks lost | Incoming accepted | Mean reader tokens |
|---|---:|---:|---:|---:|---:|
| A17 keyword replay | 31 | 54 | 2 | 84 | 2,736 |
| Strict source retention | 31 | 54 | 2 | 84 | 2,721 |
| Perfect retention bound | 32 | 56 | 0 | 84 | 2,668 |

## What the comparison isolates

We rebuilt scores for the frozen A17 candidate pools with the pinned local MiniLM cross-encoder and reused A20's fusion ranks. All 42 answerable LongMemEval S development cases reproduced A17's overlap selection, score, message IDs and order, raw and incoming token counts, eviction count, reader text and reader token count. The local score cache is under `instance/answer_transfer/pair-scores-a21/`.

The A17 packer allows an incoming message to replace the last original occurrence of a matched question term. Strict retention requires an original occurrence to survive. Both use identical incoming choices, rank order, top-pair protection, two slots, 800 incoming tokens and a 3,200-token context. Strict retention would revert to the original paired context if the entire selected set failed to fit. No additions were rejected.

The separate bound keeps the same incoming messages and uses labels to preserve every prior pair with annotated evidence. It relaxes rank and term protection, dropping the fewest other pairs needed to fit. All 42 witnesses fit both raw and reader budgets. Their token counts describe feasible examples, not an optimization target. No answers were generated or regraded.

## Why the rule missed

- Strict retention removed two losses of original query terms. The only changed contexts were d6233ab6 (still 0/2 marks) and gpt4_0a05b494 (still 2/2).
- The actual evidence losses occurred elsewhere. On ef66a6e5, retaining the original competitive sports clue alongside the new one would recover 2/2. On a3838d2b, perfect retention improves 3/6 to 4/6. Neither eviction removed the last original occurrence of a matched term.
- A18's two-message bound reached 38 complete sets from this same pool. With perfect retention of the A17 keyword choices we reach 32. Closing the remaining six-set gap requires changing incoming choices. This is an evidence ceiling on development data, with no demonstrated answer gain.

## A22 | Separate pair ranking from message choice

Freeze the two selected pair IDs for each A17 keyword result. Enumerate choosing either member from each pair or skipping it, under the existing budgets. Compare the best feasible evidence coverage against 32 with fixed messages and 38 with the full pool. Add a full-pool control requiring distinct pairs. Use labels only for the diagnostic. Count which cases need different pair IDs and which need another member of an already selected pair. Target the larger recoverable gap before spending on another reader evaluation.

## Reproduce

From the repository root with A17 caches and local models, the second command also rebuilds missing pair scores. All 141 offline tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/transfer_replay.py
venv/Scripts/python.exe experiments/archive_memory/fixed_eviction.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Per-question results](cases.csv) · [Score replay](../../../experiments/archive_memory/transfer_replay.py) · [Eviction comparison](../../../experiments/archive_memory/fixed_eviction.py) · [Tests](../../../tests/test_fixed_eviction.py)
