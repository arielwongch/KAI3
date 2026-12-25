# A26 | Does user-first selection generalize?

**The evidence gain repeated on fresh questions. Keep the current production policy.** User-first completed 35/42 sets versus 33/42 for the whole-pair keyword control, with two prior marks evicted by each. It passed A25's primary criterion. A separate stress test exposed a blind spot when the missing evidence comes from an assistant.

## Frozen primary comparison

| Method | Complete /42 | Marks /72 | Recovered | Evicted | Mean incoming tokens | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| Starting paired retrieval | 30 | 52 | 0 | 0 | 0 | 2,946.48 |
| Whole-pair ranking + keyword | 33 | 56 | 6 | 2 | 369.48 | 2,720.14 |
| User ranking + user first | 35 | 60 | 10 | 2 | 191.14 | 2,693.29 |

Two wins, zero losses and 40 ties on completeness. The two wins were a preference (195a1a1b, category total 2/5 to 3/5) and a knowledge update (dad224aa, 6/7 to 7/7). Both methods completed 7/7 user, 3/7 multi-session, 6/7 temporal and 9/9 assistant questions. A partial clue was traded for another on gpt4_f2262a51. Multi-session coverage remains weak.

All 20 initially missing marks were user-authored. Fourteen were in the candidate pool. User-first recovered ten versus six. It reduced incoming tokens by 48.3%, while total reader context fell by only 1.0%. Only two questions separated the methods. This evidence comparison is too small to establish a reliable accuracy gain. No new answers were generated or graded.

## Assistant recovery

1. **Natural histories.** All nine assistant marks were present initially and survived. Both methods also completed 21/21 separately reserved assistant questions, all complete before packing. Eighteen of those marks were authored by the assistant and three by the user. The natural samples provided zero opportunities to recover a missing assistant mark.
2. **Conditional member check.** Given each pair containing a marked assistant message across those 30 questions, keyword selection offered the assistant evidence in 22/27 and user-first in 0/27. All 27 pairs also contained a user message.
3. **Exploratory stress test.** For each of those 30 questions we moved the highest-ranked original pair to the end of the candidate pool, leaving the remaining original context intact. Pair removal used fusion order alone. We rescored the moved pair, reran both policies, and used labels to count recovery. This created 21 missing assistant marks. The control recovered **16/21** and user-first **0/21**. Neither recovered the one displaced user mark. This intervention tests behavior under a specific failure and does not estimate its frequency.

When a mixed pair contains the needed assistant statement, the hard user-first rule discards that statement before the optimizer can choose it. Ranking alone cannot repair this. Keep the stress results out of the primary totals.

## Cohort and checks

The [manifest](cohort.json) froze the 42 answerable IDs before scoring and reserved eight unanswerable IDs for later reader tests. The experiment excluded prior question families including abstention variants, repeated questions and overlapping answer-session IDs. Only five fresh preference questions remained. Relative to A17 we reassigned one slot each to multi-session, temporal and knowledge-update questions. Full histories can share distractors.

A content audit found no repeated answer conversation from prior runs in the primary cohort. Two primary histories shared one answer conversation despite distinct IDs. Removing the later occurrence (9a707b82) left 34/41 versus 32/41 with two evictions each.

We reused the A17 discovery procedure, pinned scorer, A25 rules and standard joint optimizer with two incoming slots, 800 incoming tokens and 3,200 raw and reader context tokens. The audit checked ordered IDs, pair membership, intact prior pairs, role fallback and token counts. All 162 offline tests passed. No paid calls or production changes.

## A27 | Test a speaker fallback

Compare the two fixed controls with a third policy that routes explicit requests to recall an earlier assistant reply to the whole-pair keyword path. Use only query text for routing. Keep user-first for personal facts. Record the route before looking at labels. Test both ordinary histories and the same lead-removal challenge. Also measure how often the router sends personal questions down the assistant path.

Target at least 35 complete primary sets, at most two prior evictions and at least 16/21 displaced assistant marks recovered. These are now development checks. Require independent validation before rollout, including answer quality and abstention. No paid reader run recommended yet.

## Reproduction

From the repository root with local LongMemEval S data, the A17 manifest and cached models. Reuse the local A26 cache to skip completed histories.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/fresh_user_transfer.py
venv/Scripts/python.exe experiments/archive_memory/fresh_user_audit.py
venv/Scripts/python.exe experiments/archive_memory/fresh_assistant_check.py
venv/Scripts/python.exe experiments/archive_memory/fresh_member_probe.py
venv/Scripts/python.exe experiments/archive_memory/fresh_recovery_stress.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Marks](clues.csv) · [Speakers](speakers.csv) · [Reserve](assistant-summary.csv) · [Reserve marks](assistant-clues.csv) · [Member check](member-probe.csv) · [Stress cases](stress-cases.csv) · [Stress marks](stress-clues.csv)

[Transfer](../../../experiments/archive_memory/fresh_user_transfer.py) · [Audit](../../../experiments/archive_memory/fresh_user_audit.py) · [Assistant reserve](../../../experiments/archive_memory/fresh_assistant_check.py) · [Member probe](../../../experiments/archive_memory/fresh_member_probe.py) · [Stress test](../../../experiments/archive_memory/fresh_recovery_stress.py) · [Tests](../../../tests/test_fresh_user_transfer.py)
