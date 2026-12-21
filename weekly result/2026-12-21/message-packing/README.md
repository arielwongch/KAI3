# A16 | How much of a dialogue pair should the reader see?

**Keep single-message packing as the next research baseline. Test a cheap selector before adopting the extra model call.** On LongMemEval, it raised complete evidence coverage from 31/42 to 39/42 at 3,200 tokens. On LoCoMo the gain was one case. Restoring companion messages when space allowed produced no additional complete sets. Production defaults are unchanged.

## Results

All 250 development questions ran. A complete case contains every marked message. The denominators exclude unmarked and abstention cases. Multiple means two or more marked messages. Only the historical 6,000 reference exceeds the 3,200-token reader cap.

| Policy | LoCoMo /156 | Multiple /63 | LongMemEval /42 | Multiple /19 |
|---|---:|---:|---:|---:|
| A14 whole pairs | 106 | 19 | 31 | 11 |
| Same A14 choices, keep best message | 107 | 19 | 34 | 14 |
| Select again using single-message costs | **107** | **19** | **39** | **17** |
| Restore companions with spare capacity | 107 | 19 | 39 | 17 |
| A15 combined rule, whole pairs | 105 | 19 | 30 | 11 |
| Same A15 choices, keep best message | 107 | 19 | 34 | 14 |
| Earlier pairs at 6,000 | 114 | 25 | 36 | 16 |

**Coverage is a retrieval diagnostic.** No new answers or judgments were generated. A shorter passage can lose unmarked context such as a question, correction or pronoun reference. These are repeated development cases and the paired tests are exploratory.

## What improved

- **Preserving existing evidence.** Keeping A14's chosen pairs but trimming each to one message reduced mean LongMemEval incoming tokens from 593 to 293 and evictions from 1.92 to 1.32 pairs. This recovered three complete cases without a loss. Trimming A15 fixed both earlier regressions. Incoming costs fell from 170 to 95 tokens on conv-49-10 and from 687 to 340 on long-12.
- **Changing which evidence fits.** Recomputing costs changed selected pairs on 43/50 LongMemEval questions. Mean additions rose from 1.12 to 1.88 pairs represented by one message each. This gained six and lost one versus trimming fixed choices. Against A14 it gained eight and lost none (exact paired p = 0.0078), including all four earlier lexical wins and long-13. Against the 6,000 reference it gained four and lost one (p = 0.375). Superiority over the larger budget remains unproven.
- **Limited LoCoMo benefit.** The selected pair IDs never changed. Shortening the additions recovered conv-47-13, but on conv-44-0 it omitted a marked companion in an already incomplete case. The total retained marks stayed at 180/290. Only one of the nine A14 discovery opportunities became complete, the same as before.
- **Companions.** On annotated cases the single-message policy omitted one marked message among 302 dropped companions on LoCoMo and zero among 78 on LongMemEval. Adaptive packing restored 114 and 14 companions respectively without changing complete sets. It did not restore the missing LoCoMo mark. The three remaining LongMemEval misses were long-02, long-10 and long-18. On long-18, reselection displaced an existing marked message.

## How much did the model contribute?

After observing the gain, we reran selection with cheaper message choices. Each kept the same learned pair ranking. The overlap rule counts distinct question terms in spoken content and breaks ties in favor of the first message.

| Message choice | LoCoMo /156 | LongMemEval /42 |
|---|---:|---:|
| First | 102 | 38 |
| Last | 107 | 24 |
| Keyword overlap | 103 | 38 |
| Cross-encoder | 107 | 39 |

On LongMemEval 55/64 marked messages occupied the first position, compared with 162/290 on LoCoMo, including singleton pairs. A first-message rule captured seven of the eight net gains on LongMemEval. The learned selector beat that rule by one case and tied the last-message rule case for case on LoCoMo. This makes reducing the incoming unit the strongest finding. The incremental value of dedicated message scoring needs fresh data.

## Implementation and verification

Reuse A14's frozen mixed pools, A12 pair ranks and packing objective. Independently score each dated message of two-message candidates with the pinned local MS MARCO MiniLM cross-encoder. Retain the higher logit, with earlier messages winning ties. Only incoming evidence is shortened. Preserve timestamps, speaker labels, chronological order, the best original pair and covered question terms. Allow at most two additions totaling 800 tokens. Adaptive packing first selects single messages, then restores the most companions that fit without any further eviction, breaking ties by companion score.

CPU scoring covered 13,302 LoCoMo and 2,662 LongMemEval messages, averaging 0.98 s and 4.85 s per question respectively, on top of cached retrieval. These are full-pool experiment costs. Incoming token savings mainly preserve original history. Mean final context under single-message selection was 3,140 and 2,969 tokens respectively.

All 117 tests passed. Replayed all A14 and A15 controls. An independent audit reconstructed the original messages and recounted final and incoming tokens for all nine policies across 250 questions. All stayed within both caps. No external calls.

## A17 proposal

Freeze single-message packing and compare the first-message, keyword and learned selectors on fresh histories with identical reader settings. Measure answer correctness, abstention, evidence retention and latency together. Include the adaptive companion policy to catch answers that need the surrounding exchange. Track long-18 and conv-44-0 as development regressions. Avoid choosing a separate position rule per dataset based on these results.

## Reproduction

Run from the repository root with the existing A14/A15 caches, benchmark datasets, tokenizer and local model checkpoints.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/encode_turns.py
venv/Scripts/python.exe experiments/archive_memory/message_packing.py
venv/Scripts/python.exe experiments/archive_memory/message_audit.py
venv/Scripts/python.exe experiments/archive_memory/message_position.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Paired outcomes](paired.csv) · [Position controls](position-summary.csv) · [Position cases](position.csv) · [Changes](changes.csv) · [Regression trace](trace.csv) · [Costs](resources.csv) · [All main cases](cases.csv) · [Message scoring](../../../experiments/archive_memory/encode_turns.py) · [Packing](../../../experiments/archive_memory/message_packing.py)
