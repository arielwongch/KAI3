# C5 | Does splitting a question into two event searches help?

28 December 2026 · LongMemEval S · 36 reused [C3 cases](../../2026-12-27/c3/README.md)

**Keep full-question lexical lookup.** Reserving space for two separate hits fixed two temporal questions and lost three temporal questions plus one update. The result fell from 29 to 27 complete contexts. The [prespecified requirements](protocol.md) were more than eight temporal completions and zero losses against lexical lookup. Neither passed.

| Policy | Complete /36 | Temporal /12 | User /12 | Update /12 | Marks /60 | Wins / losses vs full lookup | Searches |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single pass | 25 | 4 | 11 | 10 | 49 | 0 / 4 | 0 |
| Full-question lexical | 29 | 8 | 11 | 10 | 53 | 0 / 0 | 36 |
| Weaker event first | 28 | 7 | 11 | 10 | 52 | 0 / 1 | 60 |
| Both first hits | 27 | 6 | 11 | 10 | 51 | 0 / 2 | 60 |
| **Reserve space for both** | **27** | **7** | **11** | **9** | **51** | **2 / 4** | **60** |

## What changed

- The question parser activated on nine temporal and three update questions. All 12 had hits on both sides. Eleven had two distinct hits that fit together and all 11 retained them. Ten final contexts changed, six with differences in marked evidence. A complete context retains every annotated turn.
- **Both gains came from fitting a different partner.** In `8c18457d` and `gpt4_4fc4f797`, the missing pairs stayed at position two in the proposed ordering. Changing the first hit let the 595- and 758-token pairs fit. The simple first-hit controls failed both. One other temporal miss had no split. In the fourth, the needed pair ranked fifth for the second event and remained twelfth in the final order.
- **All four losses discarded the remaining required clue.** The original first page held one of two marks. The new allocation pushed out the other. On `gpt4_1916e0ea`, pair 38 replaced required pair 81. All four losses had an event whose retained terms appeared together in a single first-page pair. This was true for eight of the 12 splits. Both gains occurred among the other four. This small post-hoc pattern suggests that a reservation can duplicate information already present. Term overlap alone cannot prove that an answer is available.
- The [six changed outcomes](changes.csv) give a two-sided exact paired p-value of 0.6875. The evidence is too sparse for a conclusion about event decomposition in general.

## Method and costs

Each lookup preserves the same prefix up to 2,400 tokens and packs original dialogue pairs in chronological order within 3,200 tokens. The parser uses only question text. Split forms include comparisons using “between”, “from”, “before” and “after”, plus timing questions coordinating two phrases. Both sides must have at least one distinctive term. Full-question lookup remains the fallback.

Each event uses the same lexical scorer. Lower best single-pair word coverage on the visible page receives priority. The primary choice maximizes the reciprocal-rank sum over distinct affordable hits in the two top-six lists. The remaining slots follow the full-question ranking and original backfill. The two controls instead promote one or both top hits. Counts include extra lexical queries only. One shared CPU replay spent 3.11 seconds searching the 36 full questions and 2.58 seconds more preparing the event orders and running 24 additional searches. Extra time includes the shared selection work and excludes final packing. No model generation, paid calls or production changes.

Both controls reproduced [C4](../c4/README.md) evidence totals and token counts per question. The seven missing turn locations and lexical ranks also matched. An independent checker reconstructed labels from raw histories and reconciled all 180 saved contexts and 20 summary rows. Nineteen tests passed, including eight new tests. The cohort overlaps prior development work. We measured evidence inclusion, not answer accuracy.

## Next experiment

On unused comparison questions, compare unconditional reservation with reserving only for event descriptions poorly covered by the prefix. Keep full-question lookup as the fallback. Include a control that tests alternative partners from the original lexical ranking to isolate the benefit of a better fit from that of separate event queries. Track losses when a clue overlaps the visible words but its value or date is absent.

## Reproduction

Use the C3 cache, C4 results, LongMemEval S dataset and local tokenizer from the repository root.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.event_retrieval.EventSearchAudit
venv/Scripts/python.exe -m experiments.event_retrieval.CheckEventSearch
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_c5_events test_c4_calendar test_d1_active_lookup
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Lexical misses](gaps.csv) · [Policy](../../../experiments/event_retrieval/EventSearch.py) · [Audit](../../../experiments/event_retrieval/EventSearchAudit.py) · [Independent check](../../../experiments/event_retrieval/CheckEventSearch.py)
