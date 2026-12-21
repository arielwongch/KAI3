# A2 | Why paired retrieval missed 70 LoCoMo questions

**Start with the 24 [retrieval checks](retrieval-checks.csv).** Each case has an identifiable missing clue and a correct full-history response. Use them for diagnosis. Measure overall gains and regressions on all 200 questions.

[All 70 cases](misses.csv) include the question, reference, predictions, judge rationale, cited turns, delivered IDs and a review note. [Summary](summary.csv) breaks them down by review label, citation coverage, question type and conversation.

## Observations

The paired reader answered 130/200. Full history answered 153/200. On the same questions, both succeeded 122 times, only full history succeeded 31 times, only pairs succeeded 8 times, and both missed 39. The 23-answer net gap hides both gains and regressions.

| Cited turns in paired context | Misses | Full history correct on those misses |
|---|---:|---:|
| None | 28 | 13 |
| Some | 18 | 12 |
| All | 23 | 5 |
| No IDs supplied | 1 | 1 |

Among the 156 questions with annotations, pairs answered 73/96 correctly with all cited turns and 14/60 with incomplete coverage. This association combines differences in question difficulty, evidence quantity and retrieval. Retrieval of all IDs does not prove the reference follows from those turns.

## Primary diagnosis

These are manual triage judgments based on the question, source turns, supplied context, predictions and evaluator rationale. A case may have multiple contributing factors. One label identifies the first thing to investigate. No original score was changed.

| Review label | Cases | First investigation |
|---|---:|---|
| retrieval | 34 | Locate missed turns that supply a name, date, event or list item. Full history succeeded on 24. |
| inference | 17 | Check whether the benchmark expects speculation, outside knowledge or a particular answer among plausible options. |
| reference | 13 | Review source attribution, unsupported precision, incomplete citations or grading. These are flags, not confirmed benchmark errors. |
| bridge | 3 | Recover context needed to interpret the cited turns, such as a preceding image or earlier identification. |
| reader | 3 | Test date arithmetic, image captions and omitted qualifiers on the same supplied context. |

### Examples

- **Missed clue, conv-41 index 11.** The original D10:13 explicitly names a school career fair. Pairs selected another fundraiser. Neighbor expansion and event notes both recovered the correct answer.
- **Missing context, conv-26 index 15.** D18:17 refers to an activity with a pronoun. The trail photo caption at D18:15 was outside the pair. Exact citation recall counted this as complete.
- **Speaker mismatch, conv-48 index 13.** The reference uses Deborah's words in D7:20 to answer a question about Jolene. Keep the source attribution intact during any retry.
- **Time inference, conv-41 index 3.** The reader recognized ten years in the family but did not subtract that from the June 2023 reporting date to estimate 2013.

Indices above are zero-based in the derived dataset. The CSV also gives the original question indices.

## Priorities for A3

Multi-hop accounts for 27/70 misses, open-domain 22, temporal 15, and single-hop 6. No adversarial questions were missed. Of 27 multi-hop failures, full history recovered 17. For open-domain it recovered only 4/22. Prioritize multi-hop coverage in the budget sweep. Review open-domain scoring separately.

1. Freeze the pair rankings. Repack the same histories at 1,200, 3,200 and 6,000 reader tokens. First measure evidence coverage offline and identify which missing turns enter at each cap.
2. Keep the 24 focused cases visible. Evaluate accuracy on the full set and report paired wins and losses, latency and tokens. Never use cited IDs to choose what the reader receives.
3. For cases still missing the clue at 6,000, compare targeted second-pass retrieval. For cases with adequate context, test the reader separately. Review the 13 flagged references blind to method before changing grading.

## Reproduction

Run `python experiments/archive_memory/paired_audit.py` with the saved run files present. It checks original question mappings, source histories, delivered text, case identities and complete review coverage. It joins the [manual labels](../../../experiments/archive_memory/paired_review.txt) to the saved outputs and writes the three CSVs plus the complete reader contexts to local instance/archive_memory/paired_review_contexts.json. No provider calls are made.

The other_correct column lists eight alternatives checked individually where successful. The alternatives are individual fusion, tiered retrieval, neighboring windows, MMR, graph, profiles, mixed and episodes. At least one succeeded on 29 misses. On 32 misses neither those alternatives nor full history succeeded. These are retrospective comparisons, not deployable selection accuracy.
