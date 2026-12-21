# Memory leaderboard | 21 December 2026

[Open the sortable comparison](index.html) or download the [full CSV](leaderboard.csv). The [diagnostic subset](diagnostic.csv), [raw retrieval checks](retrieval.csv) and [prompt trials](prompts.csv) are also available separately.

## Findings

- **LoCoMo diagnostic, 13 methods on 200 questions.** Among bounded methods, adjacent pairs lead at 130/200. They gained 49 correct answers over repeated compaction with nearly identical mean reader context (3,200 vs 3,233 tokens). The trade-off is persistent storage. Per history, pairs use about 115 KB of text and 462 KB of vectors plus a lexical index. Repeated compaction keeps about 12 KB of active text. Full history scored 153/200.
- **LoCoMo historical, 25 methods on 100 questions.** Full context scored 72/100 and one-shot 50% scored 61/100. This sample used the first ten questions per history. It contains no adversarial questions. Prompt versions, tokenizers and resume histories differ. Keep these scores separate from the diagnostic set.
- **LongMemEval S cleaned, nine methods on the same 50 questions and histories.** Full context scored 47/50. Repeated 75% scored 25/50, followed by 25% at 23/50 and 50% at 22/50. The best sliding windows scored 13/50. No paired retrieval result exists here. Differences of two or three answers do not establish an optimal percentage.

## How to interpret the measurements

Correct % in the HTML is correct divided by all selected questions (success_pct). In the CSV, accuracy_pct uses judged questions. Two historical reranker runs have one failed judgment each. Answerable accuracy excludes category 5 and unjudged cases. LongMemEval has a separate question taxonomy. All diagnostic cases are judged. The 200 questions share ten histories.

Reader context and answer API tokens are means per question. The latter includes prompt, reasoning and completion where supplied by the provider. It excludes judging and memory construction. Tokenizers differ across archived runs, including full context. Seconds measure the answer request, excluding retrieval, building and judging. Provider load and concurrency varied. Reused results carry their original measurements. Reuse counts refer to recorded cross-arm reuse in the archive follow-up. Older resumes are flagged separately.

Storage values are means per history. Text is the active text payload, including only packed notes for fixed memories. Full context reads source histories directly so a zero module size does not mean zero data. Vectors and graph matrices are shown where measured. Metadata, lexical indexes, model weights, audit copies and runtime overhead are excluded. The matrix values describe the experimental builder, including the shared cosine matrix.

Write tokens cover model construction across the entire cohort. Zero can still involve local computation. Mixed, profile and episodic memories share one build including failed attempts. Tiered reuses the repeated summary. Never sum overlapping build costs. Blank fields indicate unavailable or incomplete figures. No dollar estimates are inferred.

The retrieval CSV measures complete annotated ID coverage on 156 questions. Dense-only and keyword-only controls were evaluated for retrieval alone. The prompt CSV separates answer scores from formatting and fit checks. Capture is a frozen input set. See the [prompt study](../../../experiments/compaction_prompts/REPORT.md) for its protocol.

## Rebuild offline

From the repository root with local reports in instance and data/result, run the following commands in order. No API calls are made. The second command renders this dated snapshot from the first command's CSV. Keep the source reports for reproducibility.

```powershell
python tools/memory_leaderboard.py
python tools/render_leaderboard.py
```

Next is A2, the 70 paired retrieval misses. Separate missing evidence, ambiguous evidence, reader mistakes and disputed judgments before choosing a design change.
