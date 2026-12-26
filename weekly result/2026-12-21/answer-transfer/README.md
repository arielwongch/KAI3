# A17 | Did single-message packing improve answers on fresh histories?

**No measured accuracy gain in the primary comparison.** The learned selector and whole-pair control both scored 42/50. Learned selection won one question and lost one, raised complete evidence coverage from 28/42 to 31/42 and added 4.89 seconds per query on average. Keep production unchanged. Use simple paired retrieval at 3,200 as the efficiency control and keyword-based message selection as the next compact challenger.

## Fresh LongMemEval S results

The same DeepSeek Flash reader and judge evaluated all seven methods. Accuracy includes eight unanswerable cases. Complete evidence means all marked messages were present on the 42 answerable cases. Warm time includes retrieval, packing and answering with indexes already built. Token counts include model input and output per method, excluding grading.

| Method | Correct /50 | Answerable /42 | Abstain /8 | Complete /42 | Answer tokens | Mean warm time |
|---|---:|---:|---:|---:|---:|---:|
| Paired retrieval 3,200 | 42 | 34 | 8 | 29 | 162,799 | 2.67 s |
| Paired retrieval 6,000 | 43 | 35 | 8 | 32 | 295,635 | 2.65 s |
| A14 whole pairs | 42 | 34 | 8 | 28 | 154,282 | 7.74 s |
| First message | 43 | 35 | 8 | 31 | 154,053 | 7.71 s |
| Keyword overlap | 43 | 35 | 8 | 31 | 155,045 | 7.65 s |
| A16 learned single message | 42 | 34 | 8 | 31 | 155,689 | 12.62 s |
| Adaptive companion restoration | 43 | 35 | 8 | 31 | 158,075 | 12.82 s |

The first-message and keyword methods still use learned pair ranking. They skip the second model pass over individual messages. Keyword overlap matched the larger reference's observed score with 47.6% fewer answer tokens but took about 5 seconds longer per warm query. Simple 3,200 pairs matched learned selection's accuracy and were 4.7 times as fast. The sample does not establish equivalence or a reliable winner. Each answer was sampled once, and the same model family graded it.

## Why the A16 improvement shrank

The earlier 39/42 was evidence coverage on a development set. On these new histories single-message packing reached 31/42 coverage and 34/42 answer accuracy among answerable questions. Its coverage advantage over whole pairs shrank from eight to three cases. All 31 complete cases received correct answers. Another three answers passed with incomplete marks.

- **One win.** On gpt4_9a159967 the learned context supplied all three airline clues. The reader identified United Airlines. With whole pairs it missed a marked message and gave a different conclusion.
- **Two coverage gains without an answer change.** The reader already answered the gift-total and barbecue-sauce questions correctly from partially marked contexts. Additional evidence on a3332713 and 18bc8abd did not change correctness.
- **One loss.** On 06f04340 neither context had the marked homegrown-ingredients message. The learned answer declined to infer the ingredients. The whole-pair answer made conditional recipe suggestions that the personalization rubric accepted. This result depends on how the judge interpreted a preference question.

The primary paired test had one win, one loss and 48 ties (two-sided exact p = 1.0). Compared with 6,000 pairs, learned selection won two and lost three. On the 20 cases with multiple marks, learned selection answered 15 correctly versus 14 for whole pairs and 16 for keyword overlap. See [case review](review.csv) and [paired comparisons](paired.csv).

## Where the eight learned-selector errors occurred

Three errors were preference questions, three temporal and two multi-session. All eight had incomplete evidence. Across those cases 15 marked messages were missing.

| Location | Missing marks |
|---|---:|
| Outside both original context and candidate pool | 4 |
| In a candidate pair that was not selected | 8 |
| Evicted from the original context | 3 |
| Dropped companion of a selected pair | 0 |

These counts locate missing annotations and do not prove the cause of each reader error. For example, the furniture-count question lacked three candidate messages across the selected context, and the two-addition limit may constrain recovery. Restoring companion messages cannot address a pair that was never selected.

## Protocol and cost

- The frozen cohort matched the earlier six question-type quotas and eight abstentions. We excluded 115 dataset rows using previous run manifests and development ID files, including related abstention variants. Selection sorted a fixed hash within each stratum and took abstentions first. All 50 full histories were distinct from the excluded histories and no question text repeated. Individual background sessions can still overlap. All ten LoCoMo histories were already in development use, so this fresh comparison covers LongMemEval only.
- The primary comparison, selected IDs and settings were recorded before scoring. We rebuilt the paired hybrid index, then the A14 mixed candidate pool and A16 message policies. The original budget tokenizer and limits apply during packing. We replaced benchmark session and message IDs with neutral ordinals for the reader because some source IDs identify answer sessions. This shortened rendered contexts. The 3,200 and 6,000 figures are caps. The reader still received dates, roles and chronology. Results should be compared within this run.
- The reader received the question, date and retrieved history only. The judge received the question, prediction and reference under the repository's LongMemEval rubric. All calls returned deepseek-flash. Exact matching prompts within one question reused the same prediction and judgment. 350 method cases used 275 distinct reader calls and 275 judge calls, accounting for 996,330 answer tokens and 42,640 grading tokens, or **1,038,970 total reported tokens**. No missing usage records. No monetary estimate is inferred from token counts.
- Times are sums of measured stages with shared work attributed to each method. Mean index builds were 31.08 seconds for simple paired retrieval and 39.29 seconds for mixed retrieval. Including index builds, mean time through the answer was 33.75 seconds for 3,200 pairs, 46.93 seconds for keyword overlap and 51.91 seconds for learned selection. Excludes grading, queue waits, model startup and file I/O. Requests overlapped with local computation.
- The audit reconstructed every prompt and checked its identity and token cap. All 123 offline tests passed. Production defaults were unchanged. This cohort has now been evaluated and should be treated as development data for subsequent changes.

## A18 proposal

Test whether better selection can fix the eight errors before paying for another large reader run. Hold the original pool fixed and compute an offline upper bound with two versus three incoming messages at 800 tokens. Separate cases requiring new discovery from those requiring protection of original evidence. Then compare a deployable selection rule against keyword overlap and simple 3,200 pairs. Reserve new cases for confirmation. Review preference disagreements separately from factual misses.

## Reproduction

The existing caches support offline re-auditing. The commands below do not call a paid service.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/transfer_audit.py
venv/Scripts/python.exe experiments/archive_memory/transfer_misses.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Protocol and IDs](cohort.json) · [Group results](summary.csv) · [Reader costs](resources.csv) · [Actual API usage](usage.json) · [All 350 answers](questions.csv) · [Transitions](transitions.csv) · [Failure locations](failure-locations.csv) · [Context builder](../../../experiments/archive_memory/transfer_contexts.py) · [Paid runner](../../../experiments/archive_memory/transfer_answers.py) · [Audit](../../../experiments/archive_memory/transfer_audit.py)
