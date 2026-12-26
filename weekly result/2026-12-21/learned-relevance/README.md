# A12 | Learned relevance scoring

**Keep the existing production defaults. Use cross-encoder rank as the next experimental baseline.** Rank weighting tied for the most complete LoCoMo cases and led LongMemEval among the A12 variants. It gained two cases on LoCoMo and one on LongMemEval versus A11. These small development gains do not establish superiority. Scoring added about one second per LoCoMo question and five per LongMemEval question on CPU.

## Complete evidence sets

All 250 questions ran. A complete set contains every marked message on a question with eligible evidence. Parentheses give wins and losses against original 3,200-token retrieval. Only the larger reference exceeds the 3,200-token reader allowance.

| Method | LoCoMo /156 | LongMemEval /42 |
|---|---:|---:|
| Original 3,200 | 103 | 26 |
| A10 complementary | 105 (+4/−2) | 29 (+4/−1) |
| A11 handcrafted | 104 (+3/−2) | 29 (+4/−1) |
| Cross-encoder score | 106 (+3/−0) | 28 (+2/−0) |
| Equal blend | 104 (+3/−2) | 29 (+3/−0) |
| Cross-encoder rank | **106 (+6/−3)** | **30 (+5/−1)** |
| Original 6,000 | 114 (+11/−0) | 36 (+10/−0) |

Against A11, rank weighting gained three and lost one on LoCoMo (paired two-sided p = 0.625), and gained two and lost one on LongMemEval (p = 1.0). On questions requiring multiple marked messages it reached 19/63 and 11/19. These are repeated development cohorts. No new answers, abstention judgments or external requests were made.

## Why rank and score behaved differently

- **Absolute scores often favored no change.** The score-based policy left 90/156 LoCoMo and 38/42 LongMemEval contexts unchanged. It broke no previously complete evidence sets on either cohort, though individual marks could still be lost. Rank weighting changed all 156 and 41/42 respectively. It found more missing clues at the cost of four previously complete sets across both datasets.
- **Useful passages can receive low scores.** On long-29 the model ranked the missing pair first with a logit of −4.70. Under our fixed conversion its gain was only 0.35, below the one-point insertion cost. Rank weighting recovered it. Of four prior lexical recoveries, rank retained long-19, long-23 and long-29, losing long-28. It newly completed long-20 and long-27 versus A11. The blend retained three, missing long-29.
- **Two-pair reasoning remains unresolved.** No variant completed any of the three A11 two-pair misses. On conv-26-0 the model ranked the two needed passages second and fourth, and on conv-50-3 second and fifth. Rank weighting included only one required pair in each. On conv-30-7 one passage ranked 26th of 34. Scoring passages independently can reward two highly ranked passages without capturing what they establish together.
- **Better ranking does not guarantee better packing.** For the 14 LoCoMo misses where all missing pairs fit the incoming allowance, the median pre-eviction rank of the exact required set improved from 192.5 under A11 to 34 with absolute scores and 45 with rank weights. The corresponding LongMemEval medians for 11 cases were 4, 2 and 1. These ranks include sets that might evict earlier clues and exclude supersets that also contain the target.

## Implementation and verification

Used the cached cross-encoder/ms-marco-MiniLM-L6-v2 checkpoint at revision 233902d25c440f23af6f7d6e94d2946bac0bee0a. Each input combines the question and one dated dialogue pair without archive IDs. Keep the full question, split long passages into overlapping windows of at most 512 total input tokens with 64 passage tokens shared, and retain the maximum logit per pair. CPU inference covered 6,768 LoCoMo pairs and 1,341 LongMemEval pairs in 8,949 windows. Mean model time after warmup was 1,030 ms and 5,135 ms respectively. Replay of all four selectors together averaged another 412 ms and 508 ms under concurrent local execution.

Reuse A11 pools and zero-, one- or two-pair packing with an 800-token total incoming limit. The lexical label in CSV files denotes the full A11 handcrafted scorer. Learned variants replace its relevance features with the sum of per-pair gains. The score arm uses 4 × sigmoid(logit / 2) and the rank arm uses 4 / (1 + zero-based rank / 3). The hybrid averages the A11 and score objectives. Keep insertion, token and eviction costs fixed. The conversions are experimental choices and were fixed before comparing results. They do not estimate probabilities of correct answers.

All 250 A11 controls reproduced prior IDs, scores and token counts. New variants peaked at 796 incoming and 3,200 final tokens. All 88 tests passed including a comparison with standard question–passage tokenization using the actual model. Labels entered after selection. Production defaults are unchanged.

## A13 proposal

Test whether scoring two passages together improves selection. Freeze a shortlist of eight using learned rank, retain the first feasible lexical choice as a candidate, and compare independent scores with direct question-plus-pair-set scores on the same combinations. Check both orders for sensitivity. First report how many required sets survive shortlisting, then compare complete evidence, regressions and CPU latency. Include a no-swap control. Validate on new histories before adoption. Wider discovery remains separate because 39 of 53 original LoCoMo misses lacked complete evidence in the pool.

## Reproduce

Run from the repository root with local checkpoint, tokenizer, benchmark data and prior experiment caches. The encoder resumes from per-question scores and checks input hashes.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/encode_candidates.py
venv/Scripts/python.exe experiments/archive_memory/learned_relevance.py
venv/Scripts/python.exe experiments/archive_memory/learned_audit.py
venv/Scripts/python.exe experiments/archive_memory/learned_passages.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Paired outcomes](paired.csv) · [Set ranks](ranks.csv) · [Passage scores](passages.csv) · [Seven regression cases](trace.csv) · [Changes](changes.csv) · [Costs](resources.csv) · [All cases](cases.csv) · [Model code](../../../experiments/archive_memory/encode_candidates.py) · [Selector](../../../experiments/archive_memory/learned_relevance.py)
