# A4 | Paired retrieval on LongMemEval

Run from the repository root in the project virtual environment. The scripts expect the original S-cleaned file, baseline50 IDs, nine archived reference reports under instance/longmemeval, and the pinned local tokenizers and embedding model. The benchmark sample is a development cohort. The existing reader and rubric are KAI3's LongMemEval adaptation.

```powershell
$env:HF_HUB_OFFLINE = '1'
python -m experiments.archive_memory.LongMemEvalPairs
# Uses the configured paid provider. The same command resumes saved cases.
python -m experiments.archive_memory.LongMemEvalPairs --evaluate
python -m experiments.archive_memory.CompareLongMemEval
```

The first command is optional. The paid command completes and verifies all frozen contexts before calling the provider. The report generator never calls a model. Local plans, reader texts, requests, answers and judgments live in instance/longmem_pairs. Preserve this directory with its matching source revision. If changing the algorithm, prompts, model or packing settings, use a new output directory for a fresh experiment.

## Comparison contract

1. Verify the source file SHA-256 and all 50 question IDs and history hashes against the historical full-context report. Require the same tokenizer, reader prompt, generation settings, judge version and model names. The comparison also verifies each of the nine controls against this reference.
2. Render the dated user and assistant messages with the existing LongMemEval allowlist. Group consecutive messages into non-overlapping pairs within session occurrences. Keep unmatched final messages. Original session IDs can repeat. The boundaries use occurrence indices. Some sessions start with the assistant, so a pair is not guaranteed to be a question and its reply.
3. Reuse the [LoCoMo archive](README.md) with MiniLM and BM25 reciprocal rank fusion. Encode long pairs as overlapping subchunks for ranking. Score by the best matching chunk. Pack only complete original units. Use question text alone for search, with no labels, question dates or gold IDs. Both caps share the frozen query ranking. Output is chronological.
4. Pass the supplied text and question date to the existing LongMemEval reader. Save the answer before the judge request. No memory update follows QA. No LoCoMo judge or prompt is used.
5. Count exact answer-bearing message IDs and evidence-session access separately after ranking. The latter requires only one intact message from each marked session. Exclude abstention cases from both evidence measures. Category accuracy includes abstentions, which are also reported separately. Exact paired tests use the two-sided binomial test on discordant outcomes. They are descriptive, with no multiple-testing correction.
6. Local index time and vectors are per history. Lookup time combines shared rank computation with each cap's packing cost. Answer seconds exclude index construction, retrieval and judging. Token totals for answers include input and generated output and exclude judging. Zero model write tokens does not imply free indexing.

[Results and case review](../../weekly%20result/2026-12-21/longmemeval/README.md)

