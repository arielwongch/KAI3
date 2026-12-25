# A25 | Should the message sent to the reader match the speaker used for ranking?

**Advance user ranking plus user-first selection to independent validation.** This was the only combination to exceed 31 complete evidence sets while losing at most two prior marks. It reached 32/42 with two evictions. The net gain is one question on development data. Keep production unchanged.

## Controlled comparison

All methods used the same 42 answerable LongMemEval S questions, frozen pools and joint optimizer. Of 22 missing marks, 18 were available. Offered counts the available marks represented by the message chosen for each candidate pair. Recovered counts those that entered the final context.

| Ranking | Message | Offered | Recovered | Evicted | Marks /70 | Complete /42 | Mean incoming | Mean reader |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Whole pair | Keyword | 14 | 8 | 2 | 54 | 31 | 399.38 | 2,735.79 |
| Whole pair | User first | 18 | 8 | 2 | 54 | 31 | 215.17 | 2,698.76 |
| User | Keyword | 14 | 9 | 2 | 55 | 31 | 274.62 | 2,709.36 |
| User | User first | 18 | 9 | 2 | 55 | 32 | 189.55 | 2,712.62 |

The winner used 52.5% fewer incoming tokens than the whole-pair keyword control. Mean reader context dropped only 0.85% because more original conversation could remain. No reader calls were made, so there is no measured answer accuracy or API cost gain.

## Why it helped

- **0edc2aef, preference.** User scoring lifted the relevant pair from rank 17 to 2. Keyword selection offered the 376-token assistant reply and the optimizer rejected the pair. User-first selection offered the marked 78-token user statement. It entered the context only when both changes were active.
- **1c0ddc50, preference.** User ranking alone recovered the second required mark. Both user-ranked variants completed this question.
- **18bc8abd, knowledge update.** Both user-ranked variants still lost the second required mark. It ranked second and was offered correctly. The optimizer chose another pair, as in [A24](../speaker-ranking/README.md).
- **gpt4_15e38248, multi-session.** With user ranking, switching from keyword to user-first lost a partial mark on this incomplete set. That offset the extra preference mark in the total count while completeness rose by one.

| Question group | Whole pair + keyword | User + user first |
|---|---:|---:|
| Preference | 2/8 | 4/8 |
| Temporal | 3/6 | 3/6 |
| Other | 26/28 | 25/28 |

The [historical A17 grader](../../2026-12-21/answer-transfer/questions.csv) rejected the control answer on 0edc2aef and accepted the other two questions with changed completeness. New answers have not been graded. All 22 missing clues were user-authored. The winning variant added 84 user messages and zero assistant messages. All eight marked assistant messages were already present and remained, so recovery of missing assistant information is untested.

## A26 validation plan

Freeze the primary comparison above before evaluating fresh histories. Exclude previously used question families, including abstention variants. Use the same model revision, pool builder, ordinary eviction, two slots, 800 incoming tokens and 3,200 total tokens. Compare the whole-pair keyword control against user ranking with user-first selection. Keep question type and evidence labels out of retrieval. Score complete sets, paired wins and losses, evictions, actual reader tokens and misses by speaker. Report any assistant-recovery challenge subset separately from the main cohort if the main sample lacks such cases.

Run the offline comparison before any paid reader evaluation. Require a positive net completeness gain on fresh data and no increase in prior marks lost. Inspect knowledge-update losses and assistant recovery before promotion. Retain unanswerable questions for later abstention testing. A paid run would need separate authorization.

## Reproduction

User ranking uses the user message score, falling back to the whole pair when no user exists. User-first selection keeps a keyword-winning user turn, otherwise chooses the first user turn, falling back to the keyword choice when no user exists. Only candidates change. Both keyword controls reproduced all 84 A24 contexts. All 156 offline tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/user_first.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [168 contexts and evicted positions](cases.csv) · [88 clue traces](clues.csv) · [Implementation](../../../experiments/archive_memory/user_first.py) · [Tests](../../../tests/test_user_first.py)

Ranks are one-based. Message positions and pair indices are zero-based. Blank ranks indicate clues outside the candidate pool. Wins and losses use the whole-pair keyword baseline. Member wins and losses use keyword selection under the same ranking.
