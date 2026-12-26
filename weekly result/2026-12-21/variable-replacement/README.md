# A7 | Variable-size evidence replacement

**Keep the current paired retriever.** Allowing one incoming pair of up to 800 tokens made all four previously excluded LongMemEval clues accessible. Requiring a new question term, date or name rejected two of them. Simply taking the first feasible lexical candidate matched A5's best lexical coverage, with four wins and one loss versus the original 3,200 context. No policy matched the 6,000 reference.

## Results

Complete evidence sets on annotated questions. Each cell shows LoCoMo out of 156 followed by LongMemEval out of 42. All replacements use a total reader cap of 3,200 tokens. Baselines were **103 / 26** at 3,200 and **114 / 36** at 6,000.

| Candidate source | A6 conditional batch 400 | One conditional pair ≤400 | One conditional pair ≤800 | First feasible pair ≤800 |
|---|---:|---:|---:|---:|
| Original question, lexical | 102 / 26 | 103 / 26 | 103 / 27 | 103 / 29 |
| Adjacent dialogue | 105 / 26 | 104 / 26 | 104 / 25 | 105 / 25 |
| Query feedback | 102 / 26 | 103 / 26 | 103 / 26 | 103 / 26 |
| Deeper hybrid ranking | 103 / 26 | 102 / 26 | 102 / 25 | 102 / 25 |

## Where the decision failed

- **LongMemEval.** The lexical shortlist contained a missing marked message for 13 of 16 incomplete cases. Ten had a feasible marked pair, eight had one passing the novelty rule, four selected one and two became complete. All four previous lexical wins ranked first among unseen pairs. The conditional policy accepted 527- and 584-token pairs and skipped 678- and 632-token pairs in favor of the second candidate. The first-feasible control recovered all four. Its wins and loss were all on multi-message questions, moving that subset from 8/19 to 11/19. The paired two-sided p-value versus baseline was 0.375.
- **LoCoMo.** No conditional swap on an annotated case needed over 400 tokens. The strongest shortlist, adjacent dialogue, contained missing evidence for only 11 of 53 incomplete cases. The first-feasible neighbor policy gained three complete sets and broke one. A6 reached the same 105 with two wins and zero losses. The single-pair rule missed conv-48-0 because the relevant pair lacked a recognized novelty signal. In A6 it rode along with another pair.
- **Implication.** Word novelty is a weak proxy for usefulness. Protecting question terms can still allow loss of an answer-bearing detail. The result also limits what replacement alone can achieve when the shortlist lacks the evidence.

## Protocol

Replayed the same 200 LoCoMo and 50 LongMemEval development questions across four candidate sources and three new policies. For each source inspect up to eight unseen pairs in existing order. Keep the top original pair, remove low-ranked pairs as needed while preserving covered question terms, and recount the chronological context. One replacement may evict multiple pairs. The conditional policies reuse A6's linked term, date or capitalized phrase rule on each candidate independently. The first-feasible control skips that requirement. Annotations enter only after selection.

The maximum observed conditional 800 context was 3,200 tokens. Evaluating all three policies together averaged 109 ms per shortlist with cached token counts, excluding candidate generation. The timing is repeated across policy rows. In the summary, over400 counts new single-pair admissions only. A5 and A6 controls lack admission-size metadata. All 54 offline tests passed. No external calls or production changes. Answer accuracy, abstention and reader latency remain unmeasured. These exploratory comparisons reuse development data.

## A8 proposal

Test whether candidate ranking can improve before changing the eviction policy again. Merge lexical and neighboring candidates, deduplicate, then rerank with a local semantic relevance score against the question. Compare against the original order and simple rank fusion at the same eight-candidate limit. Track missing evidence in the shortlist, first-choice hits and complete sets lost. Keep first-feasible packing fixed. Freeze before fresh-history and reader evaluation.

## Reproduction

With the existing A3–A6 caches, datasets and local tokenizer, run from the repository root.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/variable.py
venv/Scripts/python.exe experiments/archive_memory/variable_audit.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Paired results](summary.csv) · [Selection stages](selection.csv) · [Previous recoveries](prior-wins.csv) · [Missing evidence candidates](missing-pairs.csv) · [5,500 case rows](cases.csv) · [Source](../../../experiments/archive_memory/variable.py)
