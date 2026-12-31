# KAI3 weekly results | 31 December 2026

## Swarm round 8

**The next comparison should isolate answer brevity from speaker and time instructions.** A concise prompt improved reference overlap on identical LoCoMo inputs. On 20 previously reviewed questions, supported full answers rose from four to six. One disputed screenplay count could turn this into a gain with a regression. Keep the existing controls while testing on unused histories.

| Track | Paired result | Decision |
|---|---|---|
| [Effective dates](b8/README.md) | Correcting date prefixes raised automatic current reads from 41 to 43 and historical reads from 43 to 48 out of 72 on B7. No paired losses or mistaken erasures. | Test more date formats and competing requests. New synthetic probes needed two additional simulated reviews. |
| [Adjacent context](qualifiers/README.md) | Temporal cue and reply boundaries rose from 36 to 103 of 109. Both policies completed 58/80 evidence sets, with one gain and one loss. | Keep fixed 3,200. The reservation rule changed 69 inputs without a net gain. No new reader grades exist for those inputs. |
| [Concise reader](reader/README.md) | Output tokens fell from 1,602 to 848. Mean F1 rose from 0.175 to 0.338. Total reader tokens rose by 206. | Advance to another comparison. Do not claim a cost saving. |
| [Compaction fidelity](fidelity/README.md) | On the reserved histories, planted facts improved from 47 to 56 of 60. Natural answers tied at 4/6 across just two questions at three retention levels. | Keep natural and planted results separate. Background overlap and prior exposure limit confirmation. |

### Why these results matter

The date repair fixed a specific parsing error. The old writer split the sentence at a comma and lost the day the change took effect. The reader and retrieval results show a different problem. A preceding turn can tell us when an event happened, but reserving space for every plausible time cue can push out a more useful fact. A shorter answer can also earn more overlap credit without preserving more facts. Measure all three stages separately.

The concise reader used 80 new local Qwen2.5 0.5B answers paired with cached D4 answers. One assistant graded the anonymized sample against references and another checked the full grades against visible dialogue. The compaction comparison replays existing records. No paid calls, human labels or production changes were made.

### Next experiments

1. Hold dialogue fixed. Compare brevity alone, speaker and time checks alone, and both together. Predeclare how to handle implicit subjects and numeric paraphrases. Record supported gains and losses.
2. Reserve a predecessor only if the question needs the qualifier it supplies. Record which evidence it displaces. Test on independent histories before changing defaults.
3. Test effective dates on independently written histories under a fixed review budget. Include same-day changes, delayed corrections and ambiguous dates.
4. Obtain independent human calibration using the [existing review packets](../2026-12-29/calibration7/README.md). Find a separate source of unused natural histories before claiming the compaction prompt generalizes.

### Verification

The combined suite passed 455 tests. Four compaction replay tests passed separately. The track reports include their inputs and commands.

<details>
<summary>Offline regression commands</summary>

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
$previous = ((Get-Content 'weekly result/2026-12-29/README.md' | Where-Object { $_ -like 'venv/Scripts/python.exe -m unittest test_d6_review*' }) -split ' ' | Select-Object -Skip 3)
if ($previous.Count -lt 60) { throw 'Missing prior test list' }
venv/Scripts/python.exe -m unittest test_experiment_layout test_effective_dates test_qualifier_replay test_concise_answers test_d7_sources test_a55_search test_b7_audit test_c7_single test_compaction7 test_calibration7 @previous
venv/Scripts/python.exe -m unittest test_compaction_fidelity_replay
~~~

</details>

## Swarm round 7

**Retain the existing retrieval controls.** Neither targeted search nor a single event reservation increased the number of complete evidence sets. The next design should protect facts that identify the speaker and time of an event. The source review shows why a list of correct names can still leave part of the answer unsupported.

This finishes the [December 29 architecture follow-up](../2026-12-29/architecture-fixes.md) development round. Scripts that began on December 29 keep their original result paths and frozen inputs. B7 and this consolidated report are dated December 31.

| Investigation | Result | Decision |
|---|---|---|
| [A55 candidate discovery](../2026-12-29/a55/README.md) | Both policies retained 138/173 clues and completed 45/64 cases. One extra case became feasible, but the packer omitted the clue. | Keep four nearby proposals. Diagnose the lost feasible case before adding search. |
| [C7 event selection](../2026-12-29/c7/README.md) | Single reservations tied full lookup at 29/36. Requiring two hits at depth twelve gained one and lost three. | Keep full-question lookup. More candidates alone did not help. |
| [B7 memory updates](b7/README.md) | Preserving direct amendments produced 41/72 supported current reads versus B5's 34 and B6's 24. Zero mistaken erasures on two synthetic histories. | Retain the guard for confirmation. Keep FIFO. Skipping superseded work helped current reads but reduced historical reads from 56 to 54 under imperfect review. |
| [D7a source review](../2026-12-29/d7a/README.md) | All 69 inputs matched saved hashes. On the 20-question sample, fixed 3,200 and lookup each had 4 fully correct and supported answers. Fixed 6,000 had 3. | Keep fixed 3,200. Human calibration remains open. |
| [Reranker and A17](../2026-12-29/calibration7/README.md) | Historical Git blobs reproduced the original LoCoMo packet. Only derived comparison data changed. All 350 A17 rows were checked. | Review 84 LoCoMo responses and 20 distinct A17 inputs separately. No human labels were added. |
| [Compaction audit](../2026-12-29/compaction7/README.md) | All 25 export scores matched. Nine compaction runs had 1,200 final judgments despite 44 incomplete historical ingestions. | Keep missing usage explicit. Separate final size from cumulative rewriting. |

### What changed our interpretation

In D6 we credited the artists' names in `conv-50-40` as enough evidence. The new blinded assistant reviewer found that only the fixed 3,200 input of the two compared retained the question about childhood. Lookup preserved both names but lost that time anchor. The other evidence-loss case retained the second snake name and a caption. The gain still leaves the breeder link uncertain. These three cases were selected because the annotations changed and are excluded from the sample table.

In the December compaction comparison, one-shot, repeated and dated rewrites delivered **5.94%, 10.35% and 10.21%** of full-context bytes respectively. Their cumulative token rewrite ratios were 4.33%, 12.08% and 15.16%. Counting intermediate rewrites and measuring final reader size answer different questions. Neither establishes semantic fidelity. Both plain conditions used the same prompt, so the results cannot isolate its effect.

### Next work

1. **Correct effective dates.** Add a regression for B7's day-three statement reported on day six. Keep source day and effective day separate. Replay both current and historical reads with delayed reviews and reinstatements.
2. **Check qualifier retention.** Compare a fixed candidate list with and without adjacent speaker and date evidence under the same token cap. Count displaced evidence, unsupported claims and complete answers separately. Test on unused histories before promotion.
3. **Calibrate the existing packets.** Use the separate reviewer folders in the handoff. Preserve original judgments, distinguish priority cases from sampled agreements, and report ambiguities and paired reversals. The development sample and assistant judgments cannot establish population accuracy.
4. **Confirm compaction independently.** Compare the archived control and `recent_b` on the same fresh natural histories. Include completed historical events, negation, dates and abstention. Hold reader, tokenizer and rewrite schedule fixed. Record failures and usage gaps.

No production defaults changed. The work reused local artifacts without paid reader calls.

### Verification

All 439 tests passed in the combined offline regression run. Run from the repository root with the cached local encoder.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
$previous = ((Get-Content 'weekly result/2026-12-29/README.md' | Where-Object { $_ -like 'venv/Scripts/python.exe -m unittest test_d6_review*' }) -split ' ' | Select-Object -Skip 3)
if ($previous.Count -lt 60) { throw 'Missing prior test list' }
venv/Scripts/python.exe -m unittest test_d7_sources test_a55_search test_b7_audit test_c7_single test_compaction7 test_calibration7 @previous
~~~
