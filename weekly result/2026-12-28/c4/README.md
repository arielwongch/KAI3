# C4 | Do session dates improve a second search?

28 December 2026 · LongMemEval S · 36 C3 questions replayed offline

**Keep the D3 lexical lookup.** Calendar and recency preferences alone tied the lexical control. Adding day diversity lost one temporal completion. The combined policy missed both requirements in the [frozen protocol](../../2026-12-27/c4/protocol.md), which called for a temporal gain and no paired regressions.

| Policy | All /36 | Temporal /12 | Single-session user /12 | Updates /12 | Marks /60 | Wins / losses vs lexical |
|---|---:|---:|---:|---:|---:|---:|
| C3 single pass | 25 | 4 | 11 | 10 | 49 | 0 / 4 |
| D3 lexical | 29 | 8 | 11 | 10 | 53 | — |
| Window or recency | 29 | 8 | 11 | 10 | 53 | 0 / 0 |
| Day diversity on timing cues | 28 | 7 | 11 | 10 | 52 | 0 / 1 |
| Combined, primary | 28 | 7 | 11 | 10 | 52 | 0 / 1 |
| Day diversity on all questions | 27 | 7 | 11 | 9 | 51 | 0 / 2 |

## What changed

The frozen rule detected 16 ordering or duration cues, seven recency cues and 13 questions with neither. No explicit calendar window fired. These results cannot estimate explicit date filtering. The combined rule changed 14 candidate orders and eight final contexts. Day diversity caused the only primary regression on `gpt4_1916e0ea`. Extending diversity to every question also lost update `50635ada`.

On the temporal loss, lexical lookup fit pairs 189 and 81 (363 + 644 tokens) into 1,009 remaining tokens. Pair 81 held a required mark. Both pairs shared a February 28 report date with earlier messages. The combined rule favored January 27 pair 53 at 498 tokens, leaving insufficient room for 81. On the update loss, unconditional diversity likewise favored a different day and crowded out required pair 231.

All seven missing marks under lexical lookup had candidates. As a diagnostic, we used labels after scoring to move the required pair to the front of the second search. Six of seven fit and five completed their context, including **all four temporal misses** at lexical ranks 2, 2, 3 and 12. One update pair cost 833 tokens with only 800 left. Another fit but crowded out a second mark. This tests feasibility only.

## Interpretation and next step

A conversation date tells us when an event was reported. It can differ from the event date. Prefer testing retrieval of the two event descriptions independently on new comparison questions. Compare the original lexical lookup with one query for each event, reserving room for evidence on both sides. Evaluate explicit date windows on questions that contain them.

## Method and verification

[Calendar policy](../../../experiments/event_retrieval/CalendarSearch.py) · [Audit](../../../experiments/event_retrieval/CalendarAudit.py) · [Summary](summary.csv) · [Cases](cases.csv) · [Missing pairs](gaps.csv)

We replayed the [C3](../../2026-12-27/c3/README.md) cohort with its cached paired ranking. The single pass reproduced C3 token counts and evidence totals. Both controls matched [D3](../../2026-12-27/d3/README.md) case by case on required marks, found marks and completeness. Lookup keeps the same prefix up to 2,400 tokens. It reorders remaining lexical hits in blocks of six and fills to 3,200 with chronological rendering. All 216 contexts passed budget checks. Average local index and query-cue preparation took 0.71 ms and combined reranking 0.16 ms per case, excluding retrieval and packing.

The cohort was already evaluated. Its answer sessions were held out from the earlier C3 exclusions, with shared distractors. Evidence coverage requires every marked message and is distinct from answer accuracy. Six focused tests passed. No model generation or production change.

From the repo root with C3 caches, D3 artifacts and local tokenizer installed, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.event_retrieval.CalendarAudit
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_c4_calendar
~~~
