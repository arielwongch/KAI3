# A24 | Does the speaker matter for ranking?

**User-message ranking improved retrieval but tied the whole-pair control on complete evidence.** Keep the current control. The user variant met the eviction limit but missed the requirement to exceed 31 complete questions. No paid reader run is warranted.

## Results on 42 answerable LongMemEval S development questions

The original contexts lacked 22 annotated clues. All 22 came from user messages and 18 were available in the frozen pools. Top two and top five count missing clues whose containing pair reached that rank before packing.

| Score used to rank a pair | Top 2 /22 | Top 5 /22 | Recovered | Prior marks lost | Marks /70 | Complete /42 |
|---|---:|---:|---:|---:|---:|---:|
| Whole pair | 8 | 9 | 8 | 2 | 54 | 31 |
| Higher message score | 6 | 10 | 6 | 3 | 51 | 31 |
| User message | 10 | 13 | 9 | 2 | 55 | 31 |
| Assistant message | 3 | 8 | 4 | 3 | 49 | 30 |

The assistant message scored higher in 710 of 1,154 mixed pairs (61.5%). Among the 18 available missing clues it scored higher in six pairs. These comparisons describe the scorer on this sample. They cannot establish that response length caused the difference. All methods retained the eight assistant-authored marks already present. The absence of missing assistant marks limits what we can infer about retrieving assistant statements.

| Complete evidence | Preference /8 | Temporal /6 | Other /28 |
|---|---:|---:|---:|
| Whole pair | 2 | 3 | 26 |
| Higher message score | 2 | 3 | 26 |
| User message | 3 | 3 | 25 |
| Assistant message | 2 | 2 | 26 |

## What happened after ranking

- **Preference gain, 1c0ddc50.** The missing pair rose from rank 12 to 2 and survived packing. The resulting context contained both marks.
- **Knowledge-update loss, 18bc8abd.** Both required pairs remained first and second. Under user ranking a new third-place option cost 71 tokens against 112 for the second. Choosing ranks one and three evicted one original pair instead of two. The optimizer narrowly preferred that option (3.668750 versus 3.661944), losing a required incoming clue.
- **Preference miss, 0edc2aef.** User ranking moved the clue from 17th to second. Keyword selection represented that pair with a 376-token assistant reply while the marked user message cost 78. The optimizer selected ranks one and three. Simply forcing the top two would still miss this clue.
- **Partial gain, gpt4_15e38248.** User ranking recovered a second missing clue but still left two of five marks absent.

The [A17 overlap grader](../../2026-12-21/answer-transfer/questions.csv) already accepted both questions that changed completeness. No new answers were generated or graded. These results measure evidence coverage only.

## A25 proposal

Cross whole-pair and user-message ranking with keyword versus user-first message selection. When a pair lacks a user turn, keep the keyword choice. Hold the pool, optimizer, and budgets fixed. Track the rank of each missing pair, the actual member offered to the optimizer, whether the pair was accepted and which marks were evicted. This separates ranking a useful message from actually sending it to the reader. Require more than 31 complete sets and at most two prior marks lost. Check regressions by speaker and category before considering fresh validation.

## Method and reproduction

The [experiment](../../../experiments/archive_memory/speaker_ranking.py) uses cached A23 local scores. The role variants score the requested speaker, using the higher score for repeated roles and whole-pair scoring for singletons or missing roles. All use the same keyword member selection, joint optimizer, two incoming slots, 800 incoming tokens and 3,200 raw and reader tokens. Only scoring diagnostics use annotations and question categories. All 84 A23 whole-pair and maximum-score keyword controls matched. All 153 offline tests passed. Production defaults are unchanged.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/speaker_ranking.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Group results](summary.csv) · [168 contexts](cases.csv) · [Clue ranks](clues.csv) · [Speaker comparisons](speaker-scores.csv) · [Tests](../../../tests/test_speaker_ranking.py)
