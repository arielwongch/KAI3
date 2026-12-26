# A41 | Does joint replacement transfer to new question types?

26 December 2026 · LongMemEval S · 40 previously unused question families

**Keep A39 as the faster comparison and A40 as an experimental option.** A40 net relevance retained every prior mark and reached the maximum complete evidence available from the proposed messages in each group. A39 matched it on every completion. Joint selection added one partial mark on temporal reasoning at roughly half a second more packing time per history. This run gives no reason to promote it as the default.

## Temporal reasoning

| Policy | Complete /20 | Marks /39 | Prior marks lost | Mean reader tokens |
|---|---:|---:|---:|---:|
| Initial context | 13 | 30 | 0 | 2931.95 |
| A35 | 16 | 35 | 2 | 2859.55 |
| A39 guarded | 18 | 36 | 0 | 2879.65 |
| A40 count | 18 | 36 | 1 | 2820.45 |
| A40 net relevance | 18 | 37 | 0 | 2829.15 |

A40 won two questions against A35, lost none and tied 18 (paired exact p = 0.50). Both wins came from retaining existing evidence. On e4e14d04, A35 recovered one missing message but discarded another required one. On gpt4_6ed717ea, A35 broke an already complete context. Both A39 variants avoided these losses. A40 net relevance changed four contexts relative to guarded A39 and gained one mark on gpt4_f420262d without completing it.

### Two remaining misses

- **gpt4_f420262d** needed two user messages. One was proposed. The other, position 368, ranked seventh among pool users and twentieth among all messages. It never reached the joint selector. The two together cost 197 incoming tokens.
- **gpt4_ec93e27f** needed position 125, a 108-token user message absent from the retrieval pool. Expanding the shortlist alone cannot recover it.

A label-aware diagnostic constructed a complete context for each by dropping one unmarked prior pair and adding only the missing evidence. It relaxed the original pool, shortlist, term coverage and rank constraints. Neither case demonstrates that the live selector could identify those messages. With the actual proposals, none of the feasible combinations completed either question.

## Knowledge updates

| Policy | Complete /20 | Marks /40 | Prior marks lost | Mean reader tokens |
|---|---:|---:|---:|---:|
| Initial context | 15 | 34 | 0 | 2941.60 |
| A35 | 20 | 40 | 0 | 2840.75 |
| A39 guarded | 20 | 40 | 0 | 2833.60 |
| A40 count | 20 | 40 | 0 | 2818.05 |
| A40 net relevance | 20 | 40 | 0 | 2835.30 |

All five replacement policies reached full coverage. The sample cannot distinguish their ability to recover more evidence. A reader might still choose a superseded fact even with all marked messages present. No reader or judge was called.

## Cost and scope

| Median per history | A39 greedy routines | A40 joint routines | Prior scoring shared by both |
|---|---:|---:|---:|
| Temporal | 152 ms | 614 ms | 1.03 s |
| Updates | 155 ms | 667 ms | 0.99 s |

Each timer covers the corresponding family of variants together in a single fixed-order CPU run. The difference between medians is 462 ms and 512 ms respectively. Timings exclude common retrieval and proposal construction. Both policies reuse the same relevance scores.

Before retrieval, we verified the A40 policy fingerprint and froze 20 cases per category in deterministic hash order. We excluded earlier families, abstentions, repeated questions, shared answer-session IDs and duplicate answer-session content, including across the new groups. Distractor sessions can overlap. Other eligible questions remain unused. The primary endpoint was paired complete evidence per category. This tests transfer across categories, not replication on fresh multi-session questions.

Seven policies produced 280 audited contexts under the same 800 incoming and 3,200 raw and reader token caps. We verified 1,029 feasible joint options and the selected rows. All 232 tests passed. No production changes.

## A42 recommendation

First measure how much widening the proposal set from four to eight ranked users could recover with the existing retrieval pool. Compare that with adding same-session neighbors to the pool under a fixed candidate budget. Measure the attainable ceiling for each change before tuning relevance. Then test label-free selection against frozen A39 and A40, keeping three incoming slots, at most one eviction and the original token caps. Report prior marks lost, paired changes and latency. Use these 40 histories for development and preserve unused families for validation. Check answer accuracy separately, particularly whether the reader resolves conflicting updates.

## Reproduction

Run from the repository root with the local benchmark and models. The first command resumes from validated per-question cache files.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/joint_transfer.py
venv/Scripts/python.exe experiments/archive_memory/joint_transfer_audit.py
venv/Scripts/python.exe experiments/archive_memory/joint_transfer_misses.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_joint_transfer test_joint_replacement test_replacement test_pair_transfer test_pair_context test_third_message test_adaptive_slots test_second_slot test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Cohort](cohort.json) · [Summary](summary.csv) · [Paired results](paired.csv) · [Cases](cases.csv) · [Changes](changes.csv) · [Feasible options](options.csv) · [Timing](costs.csv) · [Medians](medians.csv) · [Limits](limits.csv) · [Misses](misses.csv)
