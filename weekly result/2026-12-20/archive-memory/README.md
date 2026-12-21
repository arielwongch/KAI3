# LoCoMo follow-up | Searchable dialogue memory | 20 December 2026

**Use paired-turn retrieval as the next experimental baseline.** It answered 130/200 correctly, compared with 81/200 for repeated compaction at almost identical reader cost. It improved all ten conversations. The next challenge is finding several related facts scattered across a history.

## What changed

We built a local searchable archive of original turns. [LongMemEval](https://arxiv.org/html/2410.10813v2) inspired short dialogue units and chronological reading. [Reciprocal rank fusion](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf) combines MiniLM semantic search with BM25 keyword search. [MemGPT](https://arxiv.org/abs/2310.08560) inspired a separate summary and searchable archive. These experiments isolate selected ideas. They omit learned paging, agent tools, extracted facts and time filters.

We used the same 200 questions, DeepSeek reader and binary judge as the earlier comparison. Each reader got at most the tokens used by repeated compaction on that conversation, ranging from 1,107 to 6,208. All 600 fresh answers were judged. Two malformed judgments required retries. The previously saved full-context and repeated runs provide references.

| Method | Correct | Answerable | Multi-hop | Temporal | Open domain | Single-hop | Adversarial | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Questions | 200 | 159 | 41 | 41 | 36 | 41 | 41 | |
| Full context | 153 | 113 | 29 | 32 | 14 | 38 | 40 | separate tokenizer |
| Repeated 50% | 81 | 42 | 11 | 9 | 7 | 15 | 39 | 3,232 |
| Fusion, individual turns | 120 | 80 | 12 | 24 | 9 | 35 | 40 | 3,177 |
| Fusion, adjacent pairs | **130** | **89** | 14 | 26 | 14 | 35 | 41 | 3,200 |
| Summary + individual fusion | 122 | 82 | 15 | 26 | 9 | 32 | 40 | 3,190 |

## Why the methods differed

**Keyword and semantic search cover different misses.** Of 156 questions with evidence IDs, semantic search retrieved every annotated turn for 80, keyword search for 77, and fusion for 97. Of the 97, 20 were complete only in the semantic control, 18 only in the keyword control, 56 in both and 3 in neither. Fusion also lost 7 that one control covered. These two single-retriever controls were scored on evidence only.

**Pairs often give the reader the missing context.** Pairs won 16 answers and lost 6 against individual fusion, despite slightly lower complete evidence coverage (96 vs 97). In conv-47, derived question 10, individual fusion retrieved the question about gaming devices but missed D23:10. Pairing delivered the reply identifying the Sennheiser headphones and Logitech mouse. In conv-26 question 7, both retrieved the reference to last year's Pride festival. Pairs also retrieved Melanie's confirmation and the reader inferred 2022. These examples suggest a mechanism. Changing the unit also changes ranking, so a controlled neighbor expansion test is needed.

**Pairs can displace better individual matches.** In conv-41 question 11, individual fusion found D10:13 about a school career fair. Pairs missed it and answered with a different fundraiser. Among answerable questions under a 1,500-token cap, pairs scored 25/64 vs 26/64 for individual fusion. At higher caps they scored 64/95 vs 54/95. These groups contain different histories. A budget sweep on the same questions is needed.

**A permanent summary competes with original evidence.** Keeping the repeated summary and replacing the recent tail with search gained 41 correct answers over repeated compaction. It gained just two over individual fusion (16 wins, 14 losses). Under 1,500 tokens it left room for 5.9 raw turns on average vs 21.3 for individual fusion. Complete raw evidence dropped to 75/156. Summaries can still convey facts without the original IDs. The tiered method also carries the prior summary's 532,287 write tokens.

**Search helped most with older evidence.** Pairs gained 27 and lost 1 against repeated compaction on early-only questions (35 vs 9 correct out of 59). They scored 39 vs 22 on 57 late-only questions, and 13 vs 10 on 40 questions spanning both halves. Overall they gained 59 answers and lost 10. Both original-turn methods require retaining a searchable archive.

## Where the best method still fails

All 156 annotated evidence sets would fit alone as original turns. Pairs retrieved all cited IDs on 79/93 single-source questions but just 17/63 multi-source questions. When complete, the reader answered 73/96 correctly. When incomplete it answered 14/60 correctly. Ranking and reading both deserve investigation. Annotated turns can omit context or contain errors. No gold IDs entered retrieval.

The broadest remaining gap is multi-hop QA, with pairs at 14/41 and full context at 29/41. A single model judge, one run per arm, reused histories and the deliberately balanced sample limit generalization. This test measures historical QA, not task continuity, deletion, or corrections in live chat.

## Resources and verification

| Method | Float32 vectors across ten histories | Mean local ranking + packing | Total answer API tokens |
|---|---:|---:|---:|
| Individual fusion | 9,034,752 bytes | 36 ms | 689,423 |
| Pairs | 4,624,896 bytes | 34 ms | 689,769 |
| Tiered | 9,034,752 bytes | 39 ms | 690,510 |

Vector sizes exclude the lexical index, source text, metadata, runtime and model weights. Local timings share ranking work across variants and exclude construction. Answer tokens exclude judging. The new archive tests (4), semantic memory (12), hybrid memory (10) and binary benchmark tests (6) all passed. Production defaults are unchanged.

## Next experiments

1. **Isolate neighbor context.** Freeze single-turn rankings. Compare single turns, fixed pairs and expansion of the highest-ranked turns to include their immediate question or reply. Deduct every added turn from the same budget. Repeat at 1,200, 3,200 and 6,000 tokens on identical questions.
2. **Target scattered evidence.** Compare diversity-aware selection with a second retrieval pass over linked people and events. [HippoRAG](https://arxiv.org/abs/2405.14831) motivates a later graph-based comparison if simple expansion fails. Measure all-source recall, multi-hop QA, latency and storage. Check single-hop and adversarial regressions.
3. **Separate reader errors.** Review the 23 misses with complete annotated evidence. Run an offline diagnostic supplying verified evidence plus adjacent turns, clearly separated from normal retrieval. Confirm gains on fresh histories before changing defaults.

[Implementation and commands](../../../experiments/archive_memory/README.md) | [Accuracy](accuracy.csv) | [Evidence](evidence.csv) | [Paired comparisons](paired.csv) | [Question diagnostics](diagnostics.csv)

