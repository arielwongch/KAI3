# C6 | Can better packing recover the two C5 gains?

29 December 2026 · LongMemEval S · 36 reused [C3 cases](../../2026-12-27/c3/README.md)

**Keep full-question lexical lookup.** Both alternatives lost the same complete temporal case and recovered none. Six extra searches changed one further context without adding any marked evidence. Neither alternative met the [prespecified criterion](protocol.md) for testing on fresh data.

| Policy | Complete /36 | Temporal /12 | User /12 | Update /12 | Marks /60 | Wins / losses vs full | Searches | Mean tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Full question | 29 | 8 | 11 | 10 | 53 | 0 / 0 | 36 | 3,126 |
| Pack | 28 | 7 | 11 | 10 | 52 | 0 / 1 | 36 | 3,123 |
| Target | 28 | 7 | 11 | 10 | 52 | 0 / 1 | 42 | 3,122 |

A complete context includes every annotated turn. All arms preserve the same first page of up to 2,400 tokens and the same 3,200-token limit. The C5 parser identified two event descriptions in 12 questions. Pack tries to place one distinct dialogue pair per event using the top six unseen full-question hits. It maximizes the sum of event word coverage within budget. Seven questions had feasible choices, all retained. Only three final contexts changed relative to full lookup.

Target expands one side's choices by up to six hits only if exactly one event has all its terms in a single first-page pair. The selection rule stays fixed. Relative to Pack this made zero gains and zero losses.

## Why the outcomes changed

**Gains.** Neither [C5 success](../../2026-12-28/c5/changes.csv) survived. Both needed the second-ranked hit. On `8c18457d`, its 595 tokens plus the shortest alternative's 564 exceed the 1,068 available. On `gpt4_4fc4f797`, 758 plus 452 exceeds 1,110. The C5 partners (167 and 113 respectively) were outside the original top six. Both questions had partial matches on both sides, so neither triggered Target. A policy restricted to two hits from the first six could not reserve the missing clue in either case. This leaves open whether a single hit or a deeper full-question list would suffice.

**Loss.** On `2a1811e2`, pair 140 matched all right-event terms. Full lookup retained it alongside 143. Both alternatives instead paired 143 with 94 to cover the left event, whose terms already appeared together in the prefix. Combining 94 and 140 cost 1,150 against 1,036 available. This repeated one of four C5 losses. The other three stayed complete. Pack retained pairs 45 and 231 on `b9cfe692` and `50635ada`, and fell back to full lookup on `gpt4_1916e0ea`, preserving pair 81.

**Search versus selection.** Across six searches, Target added 12 candidates outside each question’s original top six. Only one added candidate was marked. On `gpt4_8c8961ae`, Target retrieved pair 104. It would fit beside 26 for 961 of 1,001 tokens. Pair 102 won instead, matching two thirds of the second event's words against one third for 104. The other changed case, `gpt4_2f584639`, already had both marks in the prefix. See [candidate costs and overlap](candidates.csv) and [context changes](changes.csv). These diagnostics were added after replay and did not affect selection.

## Limits and next test

One changed completion gives a two-sided paired exact p-value of 1.0. This reused development set provides little evidence about general performance. The experiment measures annotated evidence retention only. Term overlap can miss values, dates and paraphrases.

Test whether one high-value hit is enough when the prefix already covers one event. Compare one versus two hits from the same ranked list, then widen that list separately. Score new date or value information linked to the event. Track how often marked candidates were absent, too large or outranked. Freeze the rule before validation on unused comparisons.

## Reproduction

All 36 full-question contexts matched C5 pair indices, prefixes, token counts and evidence totals. The independent check reconstructed all 108 outcomes from raw annotations and reconciled the 16 summary rows. The offline suite passed 26 tests including seven new ones. No paid calls or production changes.

Use the C3 cache, C5 outputs, local tokenizer and LongMemEval S data from the repository root.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.event_retrieval.EventPackingAudit
venv/Scripts/python.exe -m experiments.event_retrieval.CheckEventPacking
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_c6_packing test_c5_events test_c4_calendar test_d1_active_lookup
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Policy](../../../experiments/event_retrieval/EventPacking.py) · [Audit](../../../experiments/event_retrieval/EventPackingAudit.py) · [Checker](../../../experiments/event_retrieval/CheckEventPacking.py)
