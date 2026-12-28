# D1 | When should the reader request another search?

27 December 2026 · LoCoMo and LongMemEval S · 250 cached questions

**Keep the original question for a second search.** On LongMemEval, searching every time recovered four complete evidence sets with no losses. The selective rule retained three of those gains and skipped ten searches. Reducing the query to its missing terms erased the net gain. This pilot uses a deterministic controller. A language model choosing whether to call a tool remains untested.

| Collection | Decision | Complete | Marks | Wins / losses | Searches | Mean evidence tokens |
|---|---|---:|---:|---:|---:|---:|
| LoCoMo | One pass | 103/156 | 175/290 | — | 0/200 | 3167 |
| | Always | 102/156 | 173/290 | 3 / 4 | 200/200 | 3164 |
| | Selective | 104/156 | 176/290 | 3 / 2 | 124/200 | 3164 |
| | Missing terms only | 103/156 | 176/290 | 1 / 1 | 124/200 | 3162 |
| LongMemEval | One pass | 26/42 | 47/64 | — | 0/50 | 3156 |
| | Always | 30/42 | 49/64 | 4 / 0 | 50/50 | 3129 |
| | Selective | 29/42 | 49/64 | 3 / 0 | 40/50 | 3140 |
| | Missing terms only | 26/42 | 45/64 | 1 / 1 | 40/50 | 3116 |

## Controlled lookup

The [controller](../../../experiments/archive_memory/d1_active_lookup.py) reuses [A5](../../2026-12-21/iterative-retrieval/README.md) rankings and lexical search. It reads the leading whole pairs of the baseline up to 2,400 tokens. If a non-stopword content term from the question is absent, the selective policy requests one lexical lookup using the whole question. The targeted variant sends only missing terms. Always searches on every input. With no request, the original ranking supplies the remainder.

A lookup keeps the entire first page, skips duplicate pairs, fills remaining space with lexical results and backfills from the baseline. All outputs are chronological and capped at 3,200 evidence tokens. The first page is counted once. There is no extra model prompt or generated query. Search timings in [summary.csv](summary.csv) are cumulative local lexical search milliseconds per arm. The single-pass ranking was cached. These timings exclude packing, model generation and initial retrieval.

## Where the decision matters

On LoCoMo, the gate avoided losses on `conv-43-8` and `conv-47-13` while keeping all three always-search gains. It still lost `conv-30-5` and `conv-47-5`. On LongMemEval, `long-20` already contained all retained query terms in the first page, yet a second search would have recovered its missing evidence. Word overlap cannot establish completeness. Repeating only the missing terms lost a previously complete two-mark case on `long-18`.

All 250 controls matched A5 on token count and evidence totals. Costs use all questions. Completion is restricted to annotated questions, with no new answer grading. These are reused development cases with few changed outcomes. Even the four-win LongMemEval comparison has a two-sided paired p-value of 0.125. Reserve fresh questions for confirmation.

## Next test

Compare selective full-question lookup with [C1 local adjacency](../c1/README.md) and a route choosing between them from the visible evidence. Hold the evidence budget fixed and include all controller overhead if adding a model. Report harms to already complete cases alongside gains.

## Reproduce

Use the local A5 inputs, cached ranks and tokenizer. The comparison command additionally requires the C1 cases.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/d1_active_lookup.py
venv/Scripts/python.exe experiments/archive_memory/d1_compare.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d1_active_lookup
~~~

[Cases](cases.csv) · [Summary](summary.csv) · [Cross-track differences](../lookup-changes.csv)
