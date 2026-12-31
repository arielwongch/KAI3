# Compaction fidelity | Round 8

**Keep the existing prompt pending independent confirmation.** The [archived study](../../../experiments/compaction_prompts/REPORT.md) reproduces exactly. Both arms scored 4/6 on the reserved natural questions. The two reversals concern one ambiguous question. There were only two reserved histories, each tested at three retention settings with synthetic project facts inserted. No new reader or provider calls were made.

| Split and question type | Control | recent_b | B gains | B losses |
|---|---:|---:|---:|---:|
| Development natural | 0/3 | 2/3 | 2 | 0 |
| Development planted | 27/30 | 30/30 | 3 | 0 |
| Reserved natural | 4/6 | 4/6 | 1 | 1 |
| Reserved planted | 47/60 | 56/60 | 10 | 1 |
| Reserved absent invoice | 12/12 | 12/12 | 0 | 0 |

The [pairs](pairs.csv) match history, retention, checkpoint and probe. The archived total of 51/66 versus 60/66 excludes the invoice probe. Of 12 reserved completed-order probes, both got six right, control alone one, B alone four and neither one. That gives 7/12 versus 10/12. The other six net gains were two commitments, two dates, one attribution and one correction. Both arms also abstained on all six development invoices. Repeated probes are correlated.

## Why the museum reversals are inconclusive

For 0bc8ad93 the March 11 question asks about a visit two months earlier. In the source, answer_f4ea84fc_3 reports an October Science Museum visit with a friend. The January 11 turn in answer_f4ea84fc_2 mentions a History Museum lecture that month without specifying a companion. The February 18 turn in answer_f4ea84fc_1 reports a Natural History Museum tour with dad the day before. Silence about January's companion cannot establish the reference's categorical negative.

- At 75%, B retained the February 17 date and dad. Its accepted answer used that visit without the date. Control abstained.
- At 50%, control retained both companions without clear dates and chose the friend. B retained the January lecture and dated February report, flagged the timing gap and received no credit.
- At 25%, control retained dad without the date and qualified its answer. The judge accepted it. B abstained. Neither abstention at 25% or 75% followed a final snapshot containing the word museum.

All six 4dfccbf8 snapshots link Rachel, ukulele lessons and February 1. Both readers answered correctly across settings. The development gains both involve counting inherited or acquired items on 4f54b7c9. At 75% and 50%, control named the disputed tea set and typewriter but questioned acquisition. The gain cannot be attributed solely to retaining the item names. These source observations leave the saved judgments intact.

## Footprint and failures

Across the six reserved [builds per arm](builds.csv), control delivered 145,815 final snapshot bytes and B 190,846. Summed committed output divided by summed input was 20.63% and 18.16%, respectively. The 10,000-token trigger policy was shared but actual rewrite boundaries diverged. Control completed 92 rewrites in 92 attempts and B completed 87 in 90, with three retries at 50%. All 182 attempts record a token count, totaling 1,449,098 and 1,418,856 respectively. Reader and judge usage is unavailable in the score files. These counts do not measure total spend.

## Exposure screen

The frozen [exclusion list](exposed.json) intersects 500 dataset question IDs with 385 whole-word ID matches found by ripgrep across the repository, excluding the dataset and this output folder. The scan used default ignore rules and the expression `\b(gpt4_)?[0-9a-f]{8}(_abs)?\b`. This includes earlier weekly results such as C7's 2a1811e2. Mentions count conservatively as exposure. Ignored local artifacts and unrecorded work may contain additional exposures.

The [exploratory manifest](candidates.csv) also excludes named ID lists, prompt histories, exposed base or abstention counterparts and prior sessions matching annotated evidence after stripping the answer_ prefix. It selects up to four temporal, four abstention and four explicit “not functioning” cases in ID order with disjoint session IDs across selections. Four temporal histories and one negative GPS case qualified for this shortlist. The two unseen abstention IDs have exposed base histories. All five candidates share 11–19 background session IDs with earlier data. **Zero qualify for fully independent confirmation.**

The GPS diagnostic was selected by searching reference answers for “not functioning”. Selection was unblinded. Obtain new histories with completed events, dated negations and genuine abstentions before confirmation. Freeze identical source boundaries, tokenizer revision, retention targets, reader, judge and retry rules per pair. Keep natural inputs free of planted facts. Record every failure and missing usage field, and review date and speaker support separately from judged correctness.

Run `venv/Scripts/python.exe -B -m experiments.evaluation.CompactionFidelity` from the repository root to regenerate the CSVs against the frozen exclusions. Run `venv/Scripts/python.exe -B -m unittest discover -s tests -p test_compaction_fidelity_replay.py` for the four offline checks.
