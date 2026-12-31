# B1 | What survives fact updates?

27 December 2026 · 40 synthetic histories · 80 paired probes per method

**Filtering versions to the requested report date restored 12 historical answers. The primary gate failed.** Both temporal methods already had zero stale answers, so the view could not meet the required 10 percentage point improvement over both controls. This is a result about version selection under controlled writes, with no evidence yet for automatic extraction quality.

| Method | Now /40 | January 2 /40 | Stale now /24 ↓ | Correct abstentions /24 | Correct citations / correct assertions |
|---|---:|---:|---:|---:|---:|
| Dialogue pairs | 25 | 33 | 15 | 16 | 42/42 |
| Current-only facts | 40 | 16 | 0 | 24 | 32/32 |
| Unfiltered versions | 40 | 28 | 0 | 24 | 44/44 |
| Date-filtered versions | 40 | 40 | 0 | 24 | 56/56 |

The 24 stale opportunities are changes, corrections and withdrawals at the current cutoff. The 24 unknowns are eight current withdrawals and 16 never-asserted probes across both cutoffs. The eight false claims in the pair arm are also stale answers. The two counts overlap. All structured prefixes agreed across 240 snapshot checks, with zero source-text assertion mismatches. Scripted writes assume the correct operation, so this check cannot estimate false-update rates for a learned writer.

## Where the failures occurred

- All eight withdrawals were missing from the two highest-ranked raw pairs. The reader repeated the intervening claim. The other seven stale answers followed six corrections and one change.
- Replacement and removal discarded all 24 original assertions in the changed, corrected and withdrawn histories. The current-only store therefore abstained incorrectly on those January 2 questions.
- The versioned store kept those assertions. On six change and six correction probes, the two selected slots were occupied by January 3 and January 5 records. The reader correctly refused to use future evidence. Filtering before truncation let January 1 back in.
- All four methods passed both unchanged and never-asserted controls. The eight attributes use a common template. These results cannot estimate performance on independent real-world histories.

## Cost and next experiment

| Method | Structured or pair payload bytes | Build ms | Read ms | Evidence wordpieces |
|---|---:|---:|---:|---:|
| Dialogue pairs | 1,651 | 71.67 | 99.74 | 31.05 |
| Current-only | 792 | 109.46 | 68.27 | 18.88 |
| Versions | 3,115 | 110.49 | 108.56 | 19.93 |
| Filtered versions | 3,115 | 110.49 | 105.28 | 17.59 |

Version history required about 3.9 times the current-only serialized payload. Timings came from a single run on a shared machine. Use these as descriptive measurements only. Next, B2 should replay changes into a personal wiki and check each prefix against a rebuild. Add more versions than the candidate limit, delayed corrections, and distractors. Compare date filtering before and after the initial retrieval cutoff. Test automatic extraction separately on fresh histories before promoting anything.

## Scope and controls

The [protocol](protocol.md) applied the [independent review](../../../reports/architecture-reviews/2026-12-27.md) to an offline mechanism test. This is a Mem0-inspired update comparison. No claims about the deployed Mem0 service, generated answer accuracy or natural user frequencies follow from this pilot.

The [script](../../../experiments/fact_memory/TemporalFacts.py) crosses eight attributes with five final outcomes. A six-day stream contains an initial claim, a possible interim update, a final change, correction or withdrawal, and unrelated facts. Unchanged and never-asserted controls replace writes with questions. The reader answers a current and a January 2 question after all six days. Historical answers concern earlier reports, even if corrected later. A retraction means unknown. Templates repeat across attributes. The transition tests use separate toy attributes.

The experiment uses the repo’s DialogueArchive, FactStore and TemporalFactStore. Scripted operations map supersession and correction to replacement in the current-only store. A temporal view filters the same ranked version list to records active at the query cutoff before taking two. Current facts are compared against active versions after every prefix. The reader checks dates in every arm and reads the latest matching source sentence. A known withdrawal in temporal metadata resolves to the withdrawal source at or after that date. A missing claim prompts abstention, so correct abstentions include both explicit withdrawals and retrieval misses.

MiniLM and the local cross-encoder rank at most eight candidates. Pairs use archive fusion first, facts use cosine similarity. The final limit is two pairs or two source turns and 3,200 benchmark wordpieces. The raw pair arm can expose more words. All candidate lists fit within eight here. Source metadata and text were validated against ingested turns. No future source can support an answer.

Timings average warm local milliseconds, including retrieval and deterministic reading. The archive builds once per history. Structured writes run incrementally, the view shares the temporal store and the same build measurement. Storage is logical JSON payload size excluding vectors, indexes and shared source lookups. Wordpieces count supplied evidence. No generative writer, reader or judge ran. Paid write tokens and full deployment costs remain unmeasured.

## Reproduction

From the repository root with the local tokenizer and models cached, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
$env:PYTHONPATH='src;tests;experiments/archive_memory'
venv/Scripts/python.exe -m unittest test_b1_facts
venv/Scripts/python.exe -m experiments.fact_memory.TemporalFacts
~~~

[Summary](summary.csv) · [Predictions and citations](cases.csv)
