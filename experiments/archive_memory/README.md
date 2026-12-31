# Searchable dialogue memory

This experiment reuses the December 20 diagnostic questions, reader, judge and frozen repeated summaries. The archive lives in [DialogueArchive.py](../../src/DialogueArchive.py). This is an experimental read path for LoCoMo. It does not change chat defaults, register a UI module or require a new vector database.

## Design

- Index original turns or nonoverlapping adjacent pairs within a single session. The last odd turn stays alone. Store dates, speakers, captions and dialogue IDs. Exclude benchmark ID prefixes from ranking keys. Use local all-MiniLM-L6-v2 for dense search, maximum chunk cosine for long units, and BM25 with k1=1.2, b=0.75 for lexical search.
- Combine ranks with reciprocal rank fusion (k=60), omitting zero-overlap lexical votes. Resolve ties in source order. Select whole units in rank order, skipping units too large for the remaining allowance. Render chronologically and verify the entire context with the pinned provider tokenizer. Each conversation's cap is the actual number of tokens the earlier repeated control supplied to the reader.
- **Fusion** retrieves individual turns. **Pairs** retrieves pairs using the same ranker. **Tiered** keeps the entire final summary of the repeated run and replaces its recent raw tail with query-selected turns from the archive. The summary counts toward the cap. The earlier one-shot and dated arms are not used to construct memory.
- For offline comparison, dense-only and lexical-only rankings use identical single-turn units. These two controls measure retrieval only. Every online variant uses the same DeepSeek answer and binary judge functions as the benchmark. Existing repeated and full-context scores are historical controls on the same questions. The provider alias may vary over time.
- QA never enters the index. Only question text enters retrieval. Category, gold answers and evidence IDs are reserved for evaluation. A complete retrieval means every annotated ID is present as an original turn. A summary can contain the same fact without receiving credit. Missing annotations and adversarial questions do not enter evidence coverage. Exact ID coverage is a diagnostic, not a judgment of semantic sufficiency.

## Research adapted

[LongMemEval](https://arxiv.org/html/2410.10813v2) motivates the granularity comparison and chronological reading. Two adjacent dialogue turns approximate a round in LoCoMo. We omit its fact expansion, date filtering and note-taking reader to isolate granularity. [Cormack et al.](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf) provide the fusion rule. [MemGPT](https://arxiv.org/abs/2310.08560) motivates separate working and archival memory. This version uses a fixed summary and deterministic read policy without model-controlled paging.

## Reproduce

Use the project's virtual environment from the repository root. Required local inputs are dataset.json, repeated.json and full_context.json in instance/locomo_diagnostic. The paid runner saves predictions before judging and checks identity on resume. Preserve the plan and cases together. Use separate output directories for changed inputs or designs. A model call interrupted before saving can be billed again.

```powershell
python tests/test_dialogue_archive.py
python -m experiments.archive_memory.PrepareHistories
# Paid reader and judge, 600 predictions and 600 judgments for a fresh run
python -m experiments.archive_memory.RunBenchmark
# Offline analysis
python -m experiments.archive_memory.AnalyzeResults
python -m experiments.evaluation.ExplainResults
```

Outputs are in instance/archive_memory. The plan contains exact reader text, IDs, caps, tokenizer identity, local build and query timings. Cases include answers, judgments and provider request metadata. CSV rows use indices in the derived dataset. Use instance/locomo_diagnostic/indices.json for the original QA indices. Local ranking times include shared dense and lexical computation. Build time includes model warmup for the first index. Vector sizes exclude Python object, lexical index and source text overhead. The tiered variant reuses an existing summary whose original formation used 532,287 write tokens across ten conversations.


See [additional rankers](EXTENSIONS.md) for window expansion, MMR and graph retrieval.

[Fixed profile and event memory](BANKS.md) explores an independent write-time design without query-time search.

[LongMemEval transfer](LONGMEMEVAL.md) evaluates two fixed budgets on the matched development cohort.
