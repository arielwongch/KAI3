# A20 | Does a wider candidate pool help?

**Keep the frozen pool for the next selector test.** Adding 440 pairs across 42 questions increased candidate volume by 38%. Neither planned expansion raised the two-message ceiling above 38 complete evidence sets. An exploratory lexical-only expansion reached 39 on the same development data. No new answers were generated or graded.

## Controlled comparison

Each row starts with 1,161 candidate pairs in total. Reachable counts questions with every marked message in the starting context or candidate pool. Complete counts those that can also fit both incoming slots, the 800-token addition limit and the 3,200-token total limit with perfect selection and retention.

| Candidate expansion | Extra pairs | New marks discovered | Reachable /42 | Packed marks /70 | Complete /42 |
|---|---:|---:|---:|---:|---:|
| Frozen A17 | 0 | 0 | 39 | 64 | 38 |
| Up to eight lexical | 325 | 1 | 39 | 65 | 38 |
| Up to eight neighbors | 121 | 0 | 39 | 64 | 38 |
| Lexical then neighbors | 440 | 1 | 39 | 65 | 38 |
| Equal-count deeper fusion | 440 | 0 | 39 | 64 | 38 |

The combined method appends up to eight pairs from A5's lexical ranking, then up to eight unique immediate neighbors in the same session as any original retained pair, in fusion order. It skips prior and already pooled pairs. Deeper fusion appends exactly the same number of unseen pairs on each question. The single-source rows show each component independently.

## Four missing clues

| Question | Finding |
|---|---|
| 06f04340 | No positive A5 lexical match. Fusion ranked the clue 17th among unseen pairs against a budget of nine. |
| d6233ab6 | The two preference clues ranked first and ninth lexically, 45th and 46th by fusion. The eight-pair lexical cutoff left one missing. |
| a3838d2b | The temporal clue ranked 42nd lexically and 30th by fusion against ten extra pairs. Even full discovery would require three incoming marks to complete the set. |

None of the missing clues shares a session with the original retained pairs. That puts all four beyond the reach of the planned neighbor rule.

## Exploratory checks

After inspecting the missing ranks, we tried spending the combined allowance on a single source. Lexical search exhausted positive matches on some histories and added 422 pairs. It completed d6233ab6 with two messages costing 212 incoming tokens and 2,614 reader tokens. The resulting 39/42 ceiling depends on one question and needs independent confirmation. Searching one and two pairs away from the frozen candidate pool added 440 pairs and found no new marks. Two missing clues were nearby but ranked 27th and 21st in that traversal.

## A21 decision

Prioritize selection and retention. The A17 compact controls achieved 31/42 versus the existing ceiling of 38. The new ranking cache removes A19's need to approximate original eviction order. Rebuild the A17 pair reranker scores and require exact reproduction of its overlap contexts. Then compare standard eviction with source protection while holding the reranker and incoming message choices fixed. Track prior marks saved, rejected additions, complete sets gained and lost, and reader tokens. Advance only on a net gain over 31 without increasing baseline mark loss. Keep deeper lexical retrieval as a separate candidate for fresh validation. No paid run is warranted by A20.

## Reproduction and checks

All 42 rebuilt fusion rankings reproduced the saved original paired IDs and token counts. Dense, BM25 and fusion ranks plus reciprocal rank fusion scores are cached locally in `instance/answer_transfer/fusion-a20/`. These scores precede the learned pair reranker. Candidate construction uses no annotations. The A18 oracle then uses marks to maximize additions, retains marked original pairs and verifies chronological packing under raw and reader caps. This relaxes deployable eviction constraints. Every frozen result matched A18. All 294 method-question combinations had feasible contexts. All 137 offline tests passed.

Run from the repository root with cached A17 histories and local models. The discovery script also builds missing rank caches automatically.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/transfer_ranks.py
venv/Scripts/python.exe experiments/archive_memory/candidate_discovery.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Per question](cases.csv) · [Unseen ranks, one-based](outside.csv) · [Rank replay](../../../experiments/archive_memory/transfer_ranks.py) · [Experiment](../../../experiments/archive_memory/candidate_discovery.py) · [Tests](../../../tests/test_candidate_discovery.py)
