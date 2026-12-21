# A13 | Does scoring two passages together improve retrieval?

**Keep A12 independent rank scoring as the research baseline.** Averaging joint scores across both passage orders changed most LoCoMo selections but gained one complete case and lost one. It added 2.59 seconds per LoCoMo question on CPU. The evidence does not justify the extra inference for this selector. Production defaults are unchanged.

## What survived shortlisting

Take A12's eight highest-ranked passages, replacing the last if needed to keep the first feasible lexical candidate. A passage is one dialogue pair or session-ending singleton. Of 53 incomplete LoCoMo baseline cases, 14 had all missing evidence in up to two candidates costing at most 800 incoming tokens. Ten of those 14 survived shortlisting. LongMemEval retained 11 of 11 eligible sets among 16 misses. These counts precede eviction. Requiring the lexical candidate did not change either aggregate survival count.

Shortlisting preserved A12's independent selections on all 198 annotated cases. It still excluded one of the three difficult LoCoMo combinations. Restricting the list after A12 scoring saves combination work and still requires scoring the initial pool.

## Matched results

All 250 development questions ran. A complete set includes every annotated evidence message. Multiple refers to two or more annotated messages. The larger reference is the only method above the 3,200-token reader budget.

| Method | LoCoMo /156 | Multiple /63 | LongMemEval /42 | Multiple /19 |
|---|---:|---:|---:|---:|
| Original pairs 3,200 | 103 | 18 | 26 | 8 |
| A12 independent rank, full pool | 106 | 19 | 30 | 11 |
| Independent rank, shortlist | 106 | 19 | 30 | 11 |
| Joint rank, mean of both orders | 106 | 20 | 30 | 11 |
| Original pairs 6,000 | 114 | 25 | 36 | 16 |

- **Joint versus independent.** On LoCoMo, 117 of 156 annotated selections changed. Joint scoring completed conv-30-1 but lost conv-47-15 (paired p = 1.0). It retained 179 of 290 marked turns versus 181 independently. On LongMemEval three selections changed with no change in complete cases. Both retained 51 of 64 marked messages.
- **Order sensitivity.** Reversing the same text changed selected sets on 120/200 LoCoMo and 4/50 LongMemEval questions. No annotated case switched between complete and incomplete. This metric cannot tell whether different supporting text would change a generated answer.
- **Absolute-score control.** Independent and direct joint gains both reached 106/156 and 28/42. The direct version gained two and lost two LoCoMo cases relative to independent absolute scoring. Neither selected a double on annotated LongMemEval questions.

## Seven regression checks

| Case | Result with averaged joint rank |
|---|---|
| conv-26-0 | Both needed passages survived. Their combination fell from 10th to 14th before eviction. One of two marks remained. |
| conv-30-7 | One needed passage fell outside the shortlist. Joint scoring recovered the other, leaving one of two marks. |
| conv-50-3 | Both survived. Their combination fell from 11th to 18th. Only one of three marks remained. |
| long-19, long-23, long-29 | Complete under both independent and joint rank scoring. |
| long-28 | The required passage survived but neither rank policy selected it. |

## Design and cost

Reuse the pinned A12 MS MARCO MiniLM cross-encoder and frozen individual scores. Enumerate doubles with a combined incoming cost of at most 800 tokens. Score the question against two dated passages separated by the model's separator token. Forward follows shortlist order. Reverse swaps the same text. Share a 512-token input window, lending unused space to the longer passage and clipping prefixes to fit. Keep the full original passages when packing. Reader order stays chronological.

The main test uses mean raw logits to order doubles, then assigns the same sorted double gains as independent rank scoring. This holds the distribution of gains and all singleton scores fixed. The separate direct control gives a double twice the A12 score mapping applied to the mean logit. All variants allow no change, retain A11's insertion and eviction costs and cap final context at 3,200 tokens. Labels are read for diagnostics only after choices are saved.

| Dataset | Eligible doubles | Clipped doubles | Questions with no eligible double | Extra CPU time per question |
|---|---:|---:|---:|---:|
| LoCoMo | 5,600 | 0 | 0/200 | 2.59 s |
| LongMemEval | 105 | 84 | 33/50 | 0.55 s |

The 11,410 ordered inputs were scored locally. Timings exclude cached A12 inference and downstream packing. LongMemEval had limited opportunity to test joint scoring because only 17 questions had an eligible double and most doubles needed clipping. All 95 tests passed, including direct model comparisons in both orders. The audit checked 750 prior control rows. No external calls, new answers or judgments. These repeated development results measure retrieval coverage only.

## A14 proposal

Prioritize candidate discovery. Test a separate index of individual turns with their dates, retrieving by lexical and semantic similarity before mapping hits back to original pairs. Hold A12 scoring and the 3,200-token reader cap fixed. Compare equal-size candidate pools before and after mapping, first measuring how many of the 39 LoCoMo misses with incomplete A10 pools gain all missing evidence. Then measure complete sets after packing, regressions, CPU time and index size. Freeze before fresh-history and reader evaluation.

## Reproduction

Run from the repository root with the existing local checkpoint, benchmark data and previous caches. The shortlist audit can run before model inference.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/set_shortlist.py
venv/Scripts/python.exe experiments/archive_memory/encode_sets.py
venv/Scripts/python.exe experiments/archive_memory/set_selection.py
venv/Scripts/python.exe experiments/archive_memory/set_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Paired results](paired.csv) · [Shortlists](shortlists.csv) · [Regression trace](trace.csv) · [Changes](changes.csv) · [Costs](resources.csv) · [All cases](cases.csv) · [Encoder](../../../experiments/archive_memory/encode_sets.py) · [Selector](../../../experiments/archive_memory/set_selection.py)
