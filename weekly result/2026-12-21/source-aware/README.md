# A15 | Does retrieval source help select evidence?

**Keep A14 mixed retrieval as the control and turn retrieval as the simpler challenger.** Rewarding agreement and requiring diverse evidence gained no complete sets. The combined rule lost one previously complete case on each dataset. Limiting the size of each replacement preserved the baseline in a follow-up, but yielded no new complete sets.

## Matched results

All 250 development questions ran against the frozen A14 mixed pools. Counts below require every annotated message in the reader context. Changes are paired against the A14 mixed control. Each method used up to two incoming pairs, 800 incoming tokens and 3,200 final context tokens.

| Selection rule | LoCoMo /156 | LongMemEval /42 | Complete sets gained / lost across both |
|---|---:|---:|---:|
| A14 mixed | 106 | 31 | — |
| Source agreement bonus | 106 | 30 | 0 / 1 |
| Different primary sources only | 106 | 31 | 0 / 0 |
| New clue only | 105 | 31 | 0 / 1 |
| Different sources and new clue | 105 | 31 | 0 / 1 |
| Both requirements plus agreement bonus | 105 | 30 | 0 / 2 |

The combined rule changed 116/156 annotated LoCoMo contexts and 7/42 LongMemEval contexts. Complete multi-message coverage held at 19/63 and 11/19. One regression per dataset is weak evidence of a systematic difference (paired two-sided p = 1.0 each). There is no measured gain to justify adoption.

## What caused the losses?

- **conv-49-10.** A14 selected ranks 1 and 2 at 120 tokens. Requiring a novel clue and rewarding agreement selected ranks 1 and 8 at 170 tokens. That displaced the only marked turn. The clue requirement alone also broke this case.
- **long-12.** The bonus promoted an eighth-ranked pair found by all three sources. Incoming cost rose from 302 to 687 tokens and a previously retained answer-bearing message was evicted. Agreement alone reproduced this loss.
- **Earlier recovery checks.** Every rule still completed only conv-44-2 among the nine LoCoMo pools newly complete in A14. Neither conv-47-11 nor conv-47-15 was recovered. Long-13, long-19, long-23 and long-29 stayed complete. Long-28 remained incomplete.

## Was agreement informative?

For the 53 LoCoMo and 16 LongMemEval questions missing evidence from the original context, we counted candidates containing at least one missing marked turn.

| Number of sources returning a candidate | LoCoMo | LongMemEval |
|---|---:|---:|
| One | 9/465 (1.9%) | 1/97 (1.0%) |
| Two | 8/701 (1.1%) | 3/182 (1.6%) |
| Three | 22/716 (3.1%) | 11/132 (8.3%) |

Three-source candidates contained missing clues more often overall. Among the top five LoCoMo candidates, rates for one and three sources were close (9.3% and 9.8%). The retrieval methods share underlying text and ranking signals, so votes are correlated. A bonus can also favor adding more pairs, increasing eviction risk. These descriptive rates do not establish independent predictive value.

## Post-hoc cost control

After observing the regressions, we held the A14 incoming pair count fixed per question and capped incoming tokens at that question's A14 cost. An alternative had to beat the original under the same adjusted score, with the original always available as fallback. Agreement changed six LoCoMo contexts and three LongMemEval contexts. The combined rule changed zero and two. No complete-set outcomes changed across 594 annotated comparisons. The diversity-only variant could not improve the original objective by restricting the options, so its zero changes are expected. This is a diagnostic on the same data, not independent validation.

## Method and checks

A source vote means inclusion in the frozen pair, turn or session list, counted once per list. The primary source is the earliest rank across those lists, breaking ties in A14 interleaving order. The agreement policy adds 0.5 per additional source per selected pair. For two additions, the diversity rule requires different primary sources and a lower-ranked addition that introduces a question term, date or name-like phrase relative to the higher-ranked addition. Single additions remain allowed. The amount of the bonus and these feature rules are experimental choices.

The replay verified all 250 A14 control contexts and scores. The maximum observed incoming and final counts were 795 and 3,200 tokens. All 109 tests passed for the main experiment. The follow-up checked the pair count and token cap on every question. No provider requests or production changes. These are evidence-coverage results on reused development cases. Answer accuracy, abstention and end-to-end latency remain unmeasured.

## A16 proposal

Test whether keeping the same ranked candidates but packing individual messages can reduce eviction. Compare whole pairs, the higher-scoring turn alone, and both turns when they fit. Retain timestamps and speaker labels. Keep the 800/3,200 budgets and measure missing evidence recovered, marked context lost, and how often the omitted companion turn is also needed. Include both A15 regressions and the nine A14 discovery cases. Freeze the policy before reader evaluation on fresh histories.

## Reproduce locally

Run from the repository root with the A14 caches and previous local data and checkpoints present.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/source_aware.py
venv/Scripts/python.exe experiments/archive_memory/source_audit.py
venv/Scripts/python.exe experiments/archive_memory/source_bounded.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Vote counts](votes.csv) · [Case changes](changes.csv) · [Regression trace](trace.csv) · [Cost control](bounded.csv) · [Candidates](candidates.csv) · [All cases](cases.csv) · [Selector](../../../experiments/archive_memory/source_aware.py)

In the trace, each selected or required pair is shown as cross-encoder rank / primary source / vote count.
