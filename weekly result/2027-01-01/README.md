# KAI3 weekly results | 1 January 2027

## Swarm round 11

**Prioritize ranking at fixed cost.** All 31 missing LoCoMo evidence turns were already in the ranking. The existing temporal search could reach just one.

| Experiment | Finding | Next test |
|---|---|---|
| [Evidence availability](pool/README.md) | Fixed 3,200 completed 58/80 sets. Using answer labels to promote evidence showed all 80 could fit. Expanding to 6,000 without labels reached 62. | Compare both neighbors of the top eight units with deeper ranking under equal cost. Score without access to labels during selection. |
| [List assembly](assembly/README.md) | Three readers each scored 0/8 on complete lists and 0/8 on abstentions. Cited drafting more than doubled token use and missed 15/20 items. | Supply turn IDs in code and test constrained item selection with an irrelevant option. |
| [Review priority](priority/README.md) | With perfect service on the expanded parser, active-first raised current reads from 52 to 64/96 and historical reads from 67 to 77/96. It lost 17 previously correct historical reads. | Keep FIFO. Test whether accounting for expiring overrides preserves corrections that become relevant again. |

The retrieval ceiling uses known evidence. The reader and review trials use synthetic data. No production changes or paid model calls.

<details>
<summary>501 offline regression tests passed</summary>

~~~powershell
$env:HF_HUB_OFFLINE='1'; $env:CHECK_LOCAL_ENCODER='1'; $env:PYTHONPATH='src;tests'
$previous = ((Get-Content 'weekly result/2026-12-29/README.md' | Where-Object { $_ -like 'venv/Scripts/python.exe -m unittest test_d6_review*' }) -split ' ' | Select-Object -Skip 3)
if ($previous.Count -lt 60) { throw 'Missing prior test list' }
venv/Scripts/python.exe -m unittest test_list_assembly test_review_priority test_candidate_availability test_scheduled_changes test_prompt_transfer test_semantic_event test_date_clarification test_date_transfer test_targeted_qualifier test_prompt_factors test_compaction_fidelity_replay test_experiment_layout test_effective_dates test_qualifier_replay test_concise_answers test_d7_sources test_a55_search test_b7_audit test_c7_single test_compaction7 test_calibration7 @previous
~~~

</details>

## Swarm round 10

**Prioritize list assembly.** Even with complete histories, both reader prompts missed every list. Keep production settings unchanged.

| Track | Evidence | Next experiment |
|---|---|---|
| [Reader transfer](reader-transfer/README.md) | On new synthetic histories, neutral improved supported single answers from 8 to 11/12. Both scored 0/12 on lists. Neutral used 11.6% fewer tokens overall. | Compare direct answering with extracting cited items and resolving corrections. Add unanswerable controls to check whether fewer abstentions cause guesses. |
| [Semantic retrieval](semantic/README.md) | All five policies completed 58/80 LoCoMo sets and retained 86/117 marked turns. A whole-turn tense filter rejected a relevant past event due to unrelated future plans. | Keep the fixed 3,200 budget. Check how many missing answers have usable candidates before testing clause-level matching. |
| [Scheduled changes](schedules/README.md) | With four perfect FIFO reviews, current reads rose from 21 to 35/48 and historical reads from 23 to 39/48. Two corrections remained queued. | Test cancellations and independent paraphrases, then compare FIFO with prioritizing still-active corrections at equal cost. |

These are local diagnostics. The new reader and scheduling examples are synthetic. Single-answer uncertainty includes no improvement, and the scheduling grammar was tested on examples designed for it.

<details>
<summary>487 offline regression tests passed</summary>

~~~powershell
$env:HF_HUB_OFFLINE='1'; $env:CHECK_LOCAL_ENCODER='1'; $env:PYTHONPATH='src;tests'
$previous = ((Get-Content 'weekly result/2026-12-29/README.md' | Where-Object { $_ -like 'venv/Scripts/python.exe -m unittest test_d6_review*' }) -split ' ' | Select-Object -Skip 3)
if ($previous.Count -lt 60) { throw 'Missing prior test list' }
venv/Scripts/python.exe -m unittest test_scheduled_changes test_prompt_transfer test_semantic_event test_date_clarification test_date_transfer test_targeted_qualifier test_prompt_factors test_compaction_fidelity_replay test_experiment_layout test_effective_dates test_qualifier_replay test_concise_answers test_d7_sources test_a55_search test_b7_audit test_c7_single test_compaction7 test_calibration7 @previous
~~~

</details>

## Swarm round 9

**Retest the neutral prompt. Keep fixed 3,200 retrieval and leave production defaults unchanged.** The [previous round](../2026-12-31/README.md) found a promising concise prompt. On different questions it again improved token overlap, but the extra instructions produced no net gain in correct answers with visible support.

| Track | What changed | Outcome |
|---|---|---|
| [Reader prompts](reader/README.md) | Crossed brevity with speaker and time instructions, plus the original control | Neutral 8/20 supported full answers, original 6, checks alone 6, brevity alone 5, both 6. Neutral gained two and lost none under the stated rubric. |
| [Targeted retrieval](qualifiers/README.md) | Reserve preceding dialogue only for time and topic matches | Changed nine contexts versus 69 with blanket reservation. All policies completed 58/80 sets. Targeting displaced no marked turns from the fixed control. |
| [Effective dates](dates/README.md) | Transferred the date repair to two independently authored synthetic histories | Automatic historical reads rose from 17 to 48/48. In a subsequent competition test, four current reads regressed under FIFO even as the total improved. |
| [Date clarification](dates/clarification.md) | Withhold invalid or multiply dated assertions without spending review credits | On the same competition fixtures, perfect FIFO improved from 40 to 48 current and 44 to 48 historical reads, using two credits instead of four. This follow-up used the failures that suggested the rule. |

### Why the decision remains provisional

One disputed date can change the reader decision. The original names the right internship, but the visible report is on May 27 and does not establish May 23. Accepting the question's date without evidence would introduce a regression for neutral. The two assistant review passes cover reference accuracy and source support. Independent human calibration remains outstanding.

The retrieval experiment still loses relevant paraphrases. A charity event was described as a benefit game. Matching words instead selected a future aspiration. The date follow-up likewise relies on a narrow convention that future dates are invalid. It does not implement a user-facing clarification workflow.

### Next round

1. Compare neutral and original prompts by single-value and list questions on independent histories. Decide how to grade dates supplied by the question before opening the outputs.
2. Test date ranges and scheduled changes alongside ambiguous corrections with two or more valid requests competing for review. Count pending clarifications and missed updates.
3. Compare event meaning and tense with exact word overlap. Keep identical candidate and token budgets and track every displaced clue.

### Verification

473 tests passed. The offline reader replay reconstructed all 100 local inputs and verified their result bindings. The local generation used five prompts on 20 new questions from ten previously used LoCoMo histories. The retrieval replay used the earlier 80 questions. No paid calls or production changes.

<details>
<summary>Combined offline regression run</summary>

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
$previous = ((Get-Content 'weekly result/2026-12-29/README.md' | Where-Object { $_ -like 'venv/Scripts/python.exe -m unittest test_d6_review*' }) -split ' ' | Select-Object -Skip 3)
if ($previous.Count -lt 60) { throw 'Missing prior test list' }
venv/Scripts/python.exe -m unittest test_date_clarification test_date_transfer test_targeted_qualifier test_prompt_factors test_compaction_fidelity_replay test_experiment_layout test_effective_dates test_qualifier_replay test_concise_answers test_d7_sources test_a55_search test_b7_audit test_c7_single test_compaction7 test_calibration7 @previous
~~~

</details>
