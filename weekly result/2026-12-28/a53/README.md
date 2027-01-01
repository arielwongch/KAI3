# A53 | Can nearby dialogue reveal indirect evidence?

28 December 2026 · LongMemEval S · 64 reused multi-session histories

**Use surrounding dialogue for discovery and keep independent message ranking as the control.** Nearby retrieved pairs surfaced six of the 13 missing clues. All six had zero content words in common with the question in [A52's audit](../a52/depth.csv). Independent scoring kept three of the six and improved total evidence coverage from 135 to 138 of 173. It added no complete questions. The primary score blend lost six complete questions, failing the [frozen criteria](protocol.md).

## Results

The three contextual arms proposed the same four previously unseen user messages per question. The hidden columns count required messages outside the original candidate pool and starting context. Complete requires every marked message. Feasible counts questions a label-aware packer could complete on each final shortlist under the original constraints.

| Policy | Hidden proposed /13 | Shortlisted | Packed | Total marks /173 | Complete /64 | Wins / losses | Feasible /64 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mixed baseline | 0 | 0 | 0 | 135 | 45 | — | 49 |
| [A52 lexical competition](../a52/README.md) | 0 | 0 | 0 | 135 | 45 | 0 / 0 | 49 |
| Raw message score | 6 | 3 | 3 | 138 | 45 | 0 / 0 | 49 |
| **Equal blend, primary** | 6 | 4 | 4 | 127 | 39 | 0 / 6 | 47 |
| Nearby pair score only | 6 | 6 | 4 | 118 | 33 | 0 / 12 | 46 |

## What changed

- **The retrieval key worked on indirect clues.** Twelve of the 13 missing marks had a retrieved pair in their session. Their contextual ranks were 1, 1, 1, 2, 2, 3, 5, 9, 9, 10, 17 and 20. One had no anchor. The sole A52 lexical hit ranked fifth here.
- **Relevance did not reliably transfer to the neighbor.** Independent scores let 9 of 256 proposed messages through the shortlist, packing four. Three of those four were hidden marks. The blend admitted 163 and packed 77, including four hidden marks. Anchor-only packed 115, also with four hidden marks. Unmarked messages might still be helpful to a reader, but many displaced known evidence.
- **Partial gains could not complete a question.** On `gpt4_2f8be40d`, raw scoring recovered position 56 but lost 424. On `2788b940`, position 10 arrived and 431 ranked ninth. On `gpt4_731e37d7`, positions 211 and 245 entered the final context but position 257 had no same-session anchor. These three changes account for the net gain of three marks.

## Method and scope

For each unseen user message, the search key is the maximum retrieved pair relevance in that session after subtracting 0.5 per pair of separation. All original pairs and candidate pool pairs can act as anchors. We score the four best proposed messages with the pinned local CPU MiniLM cross-encoder. Raw uses their own logits, the blend averages the logit and key, and anchor-only uses just the key. The eight-message competition and packing operate on the original messages.

Computing the keys took 0.49 ms per question on average. Scoring the four messages added about 140 ms under concurrent load for the raw and blended arms. These timings exclude the original retrieval and packing. The anchor-only arm reuses stored scores.

All 64 mixed controls matched A52. The run checked chronology, at most three additions, at most one pair eviction, 800 incoming tokens and 3,200 raw and rendered tokens. The position-based check reconciled 256 contexts and four summary rows. Seventeen focused tests passed. These development histories informed the design, including the restriction to unseen user messages. No answer grades or assistant-recovery conclusions follow.

## Next decision

A post-hoc, label-assisted check on `gpt4_2f8be40d` replaced unmarked position 62 in the raw shortlist with 424. Using equal incoming scores and the A48 ceiling search, positions 56, 98 and 424 fit together and completed the case with 442 incoming, 2,798 raw and 2,570 rendered tokens. The actual raw shortlist excluded 424 before packing. This witness requires labels and does not count as a win.

Test whether independently scored candidates add distinct information before removing a useful message. Compare a higher proposal limit with a per-session quota under matched scoring cost. Preserve the baseline on complete cases and validate on fresh histories before promotion.

## Reproduction

Run with the A52 caches, cohort, tokenizer and pinned encoder available locally.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.retrieval.ContextualDiscovery
venv/Scripts/python.exe -m experiments.retrieval.CheckContextualDiscovery
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_a53_context test_a52_discovery test_packing_ceiling
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Hidden ranks](depth.csv) · [Implementation](../../../experiments/retrieval/ContextualDiscovery.py) · [Verification](../../../experiments/retrieval/CheckContextualDiscovery.py)
