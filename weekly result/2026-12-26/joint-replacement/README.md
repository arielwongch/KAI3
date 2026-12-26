# A40 | Choosing incoming messages and an eviction together

26 December 2026 · LongMemEval S · 64 development histories

**Advance net relevance to independent validation.** It completed 45/64 questions, preserved 137/173 evidence marks and evicted one prior mark. Both joint policies passed the frozen thresholds of 42 completions, 132 marks and at most six prior marks lost. Keep A35 and A39 as controls. The advantage is based on few changed outcomes in a reused cohort.

| Policy | Complete /64 | Marks /173 | Prior marks lost | Initial completions retained /19 | Mean incoming tokens | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| A35 three messages | 41 | 132 | 7 | 16 | 359.67 | 2771.27 |
| A39 greedy, one eviction | 42 | 130 | 0 | 19 | 285.53 | 2812.25 |
| A39 greedy, score threshold | 42 | 130 | 0 | 19 | 256.33 | 2821.56 |
| A40 most messages | 44 | 135 | 4 | 16 | 359.67 | 2757.08 |
| A40 net relevance | 45 | 137 | 1 | 18 | 341.94 | 2778.19 |

The net policy won five questions and lost one against A35 (58 ties, paired exact p = 0.219). Against each A39 replacement control it won four and lost one (59 ties, p = 0.375). These differences remain uncertain. Complete means all annotated messages are present. This offline experiment did not measure answer accuracy.

## Why joint selection helped

A39 could spend its only eviction on the first high-scoring message. A40 considered how much space each possible eviction freed for all the incoming messages. It reused A35's proposals and A39's cached scores. Each candidate context kept the top prior pair, preserved query terms already covered and respected the 800 incoming and 3,200 raw and reader token limits.

We considered every subset of up to three proposals with no eviction or one eligible pair removed. The empty subset keeps the original context. Both rules use the A12 relevance transform, 4 × sigmoid(logit / 2), to compare the sum of incoming scores with the score of the outgoing pair. This heuristic gives each message positive value, with no guarantee that two similar messages contribute distinct facts. The primary policy maximizes the difference. The secondary policy maximizes message count first, then the same difference. Ties favor no eviction and shorter reader contexts. No evidence labels enter selection.

- **Net relevance** recovered 46 new marks and lost one prior mark. It fixed dd2973ad, 60472f9c, a08a253f and 81507db6 from A39’s five feasible misses. On 67e0d0f2 it preferred position 64 alone over the marked position 65. Both fit together after a different eviction, which the count policy chose. This was the sole completion lost against A35.
- **The only regression against A39 for net relevance** was gpt4_d12ceb0e. The initial context already contained all three marks. Adding positions 2, 9 and 59 displaced a marked pair. Keeping the initial context or adding only 2 and 59 with a different eviction would preserve all three.
- **Maximizing count** admitted all 174 proposed messages and fixed all five A39 misses. It lost three initial completions against A39 (a4996e51, d6062bb9 and gpt4_d12ceb0e) and one other partial mark on gpt4_a56e767c. Against A35 it lost d6062bb9 and the partial mark on gpt4_a56e767c. [All changes](changes.csv) includes paired mark and eviction differences.

An after-the-fact label check over 1,679 feasible contexts gave ceilings of 47 complete and 139 marks with this proposal set and these protections. The two misses above account for the full gap from net relevance. The other 17 questions lacked required messages among A35’s proposals and the initial context.

## Runtime and verification

All 320 historical control rows matched A39, including context hashes. All 448 result rows passed the budget checks. The median time to enumerate and score both joint policies was 634 ms per history. A39’s combined greedy routine took 152 ms on the same replay. The difference between medians was about 482 ms. This is a single local run in fixed order, excluding retrieval, A35 proposal construction and model scoring. Both routines reused prior-pair scores, which previously took a median 947 ms per history to compute. Joint selection needed no extra model calls. All 227 tests passed.

## A41

Freeze the net policy before selecting a new cohort. A38 used the remaining eligible LongMemEval S multi-session histories, so check unused question families in other categories, starting with temporal reasoning and knowledge updates. Exclude reused question families and shared answer sessions. Report each category separately as a transfer test. Compare with A35 and A39 on paired completions, marks, prior losses and runtime. Use a separate multi-session source for a direct replication. Keep production unchanged while validating.

## Reproduction

Run from the repository root with A38 and A39 caches. The first command checks the prior scores and builds missing entries from local models.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/replacement_scores.py
venv/Scripts/python.exe experiments/archive_memory/joint_replacement_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Settings](freeze.json) · [Summary](summary.csv) · [Paired results](paired.csv) · [Cases](cases.csv) · [Feasible options](options.csv) · [Timing](costs.csv) · [Limits](limits.csv)
