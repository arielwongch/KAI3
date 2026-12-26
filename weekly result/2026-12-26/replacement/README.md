# A39 | When should new evidence replace prior memory?

26 December 2026 · LongMemEval S · 64 A38 development histories

**Keep A35 as the baseline.** Limiting replacement to one low-scoring prior pair preserved every initial completion, but missed some useful incoming evidence. The primary guarded policy completed 42 questions versus 41 for A35, with five wins, four losses and 55 ties. It retained 130 of 173 marks versus 132. No variant met all three frozen targets of at least 42 complete, at least 132 marks and at most six prior marks evicted.

| Policy | Complete /64 | Initial retained /19 | Newly complete | Prior marks lost | New marks | Total marks /173 | Mean incoming | Mean reader |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Initial context | 19 | 19 | 0 | 0 | 0 | 92 | 0 | 2926.62 |
| A35 | 41 | 16 | 25 | 7 | 47 | 132 | 359.67 | 2771.27 |
| Append only | 21 | 19 | 2 | 0 | 2 | 94 | 15.52 | 2939.14 |
| One replacement | 42 | 19 | 23 | 0 | 38 | 130 | 285.53 | 2812.25 |
| One replacement with score threshold | 42 | 19 | 23 | 0 | 38 | 130 | 256.33 | 2821.56 |

## What drove the result

- **Space matters.** Append only fit 11 of 174 proposed messages. It gained just two completions. The initial context used much of the available space.
- **Protecting prior evidence has a cost.** The guarded policy saved the seven marks A35 evicted but recovered nine fewer new marks. Its mean reader context grew by 50.3 tokens because more prior text stayed in place. All 19 initial completions survived, including the three A35 lost.
- **The strict score threshold had no measured evidence benefit here.** Both one-replacement policies chose the weakest eligible prior pair. The guard blocked nine attempts across four histories, all involving unmarked incoming messages and unmarked proposed victims. It saved four evictions and produced the same coverage. The experiment cannot separate the effect of limiting the eviction count from choosing the lowest-scoring victim and changing admission order.
- The 42 versus 41 difference is inconclusive (exact two-sided paired test p = 1). This is a development replay after examining A38. We measured annotated evidence, with no reader calls or answer grading.

## Remaining headroom

A label-aware check considered only A35’s proposed messages, allowing zero or one unmarked prior pair to be dropped and relaxing rank and query-term protections. Twenty-two histories fit with no eviction and 25 more fit with one. The remaining 17 lacked at least one required message among the original context and the A35 proposals. This gives a diagnostic ceiling of **47/64**, below A38’s 52/64 with access to the full retrieval pool.

All five feasible misses followed the same pattern. On 67e0d0f2, dd2973ad, 60472f9c, a08a253f and 81507db6 the first replacement admitted an unmarked message. A lower-ranked marked message then could not fit. Four were complete under A35. The diagnostic does not guarantee that the alternate packs would pass all live policy checks.

## Method and cost

We verified all 64 A35 context hashes and key measurements against A38. Each experimental policy starts from the original context and considers the same up to three A35 additions by descending individual cross-encoder score. It appends whenever possible. When space runs out, the one-replacement policies protect the highest-ranked original pair and preserve covered query terms. They drop the lowest-scoring eligible whole pair that makes the message fit, at most once per history. The guard additionally requires a strictly higher incoming score. All contexts obey 800 incoming tokens and 3,200 tokens each in raw and reader views. Labels enter only after selection.

We reused the cached incoming scores and measured additional scoring of 400 prior pairs in 602 model windows on CPU. The pinned MiniLM cross-encoder took 61.71 seconds total and 0.95 seconds median per history after warm-up. This timing excludes model loading, retrieval and packing and reflects this machine under local load. Both replacement policies use these scores. Append only needs no additional scoring.

## A40 recommendation

Test choosing the incoming subset and outgoing pair together before committing the eviction. Enumerate the eight or fewer subsets of A35’s proposed messages against each eligible prior pair and the no-drop option. Keep the same scorer, budgets and protections. Compare maximizing the number of admitted messages with maximizing summed relevance gain over the outgoing pair. Include A39’s greedy policy and A35 as controls. Check the five misses above and report every regression. Require at least 42 complete, 132 marks and fewer than seven prior marks lost before fresh validation.

## Reproduction

Run from the repository root with A38 caches and the local model. The first command reuses validated prior scores when present. All 221 tests passed. No production changes.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/replacement_scores.py
venv/Scripts/python.exe experiments/archive_memory/replacement_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Settings](freeze.json) · [Summary](summary.csv) · [Paired comparisons](paired.csv) · [Cases](cases.csv) · [Decisions](decisions.csv) · [Scoring cost](costs.csv) · [Feasibility](limits.csv)
