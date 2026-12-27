# A18 | Where does compact retrieval lose evidence?

**Keep two incoming messages for the next experiment.** On the 42 answerable LongMemEval S questions from [A17](../2026-12-21/answer-transfer/README.md), perfect selection and retention within the current pool could complete seven additional evidence sets. A third message completes zero additional sets. Only four of those seven opportunities correspond to wrong answers.

This is an offline diagnostic on development data. A17 scored 42/50 with both learned selection and whole pairs. We reused its grades and excluded eight unanswerable questions from evidence analysis. No paid calls, new reader scores or production changes.

## Results

Complete means every annotated message is present. The last column restricts that count to the eight questions the learned method answered incorrectly.

| Context | Complete /42 | Marked messages /70 | Complete on errors /8 |
|---|---:|---:|---:|
| Original paired retrieval | 29 | 48 | 0 |
| A17 learned selection | 31 | 52 | 0 |
| Same incoming choices, protect original marks | 32 | 55 | 1 |
| Perfect selection, two messages | 38 | 64 | 4 |
| Perfect selection, three messages | 38 | 65 | 4 |
| Perfect selection, no message limit | 39 | 66 | 5 |
| Perfect selection, three from full history | 41 | 69 | 7 |

Protecting prior evidence restores three marked messages but completes just one set. Better choice of incoming messages accounts for six further complete sets. Requiring each incoming message to come from a distinct pair gives identical totals at two and three slots. Among the 20 questions requiring multiple marks, coverage rises from 13 complete to at most 17 with two slots.

## What each miss needs

| A17 question | Diagnosis |
|---|---|
| ef66a6e5 | The incoming clue displaced the other required clue. Keep both. |
| 0edc2aef | A preference clue was available for 78 tokens. |
| gpt4_8279ba03 | The selector passed over a 102-token temporal clue. |
| 2c63a862 | Both temporal clues were available together for 204 tokens. |
| 06f04340 | The only marked preference clue was outside the pool. Review the grade too. |
| d6233ab6 | Both preference clues were outside the pool. |
| a3838d2b | Two prior marks were lost, one candidate missed and another absent. Full history plus retention can reach six of six. |
| gpt4_15e38248 | Four incoming marks cost 518 tokens together. Even perfect three-slot selection reaches only four of five total. |

Three already-correct answers also lack marked evidence. Annotations can omit alternative support, and recovering a mark cannot guarantee a better answer.

## How the bound was checked

The [audit](../../experiments/archive_memory/evidence_ceiling.py) verified cached context identities against the frozen cohort and checked the learned predictions and grades. It enumerated subsets of missing marked messages under the A17 incoming budget of 800 tokens, counting each original message plus one separator token. Ties favor lower cost. For each maximum it constructed a chronological context within 3,200 tokens under both original and reader formatting, keeping all prior pairs containing marks and removing the fewest other pairs needed. All 294 constructions fit. The protection experiment fixes the actual incoming choices.

These constructions use gold annotations and relax rank and query-term eviction constraints. They demonstrate feasibility under the stated budgets. A deployable selector cannot see these labels. The full-history row also relaxes candidate discovery.

[Aggregate results](evidence-ceiling/summary.csv) · [All cases](evidence-ceiling/cases.csv) · [Eight errors](evidence-ceiling/errors.csv) · [Contexts by zero-based history position](evidence-ceiling/witnesses.csv)

## Blind review pending

The [packet builder](../../experiments/archive_memory/transfer_review.py) produced 18 unique prompt responses across four questions. It includes all methods on three preference questions with split grades and both primary methods on the remaining primary disagreement. Identical prompts appear once. This targeted sample cannot estimate overall grading accuracy.

Give reviewers only the local files in `instance/answer_transfer/review-a18/`. Open `review.html` and save a separate copy of `blank.csv` per reviewer. Score correctness before opening the dialogue, then score support independently. Method names and automated grades stay in the parent directory's `a18-review-key.json`. Context length can still hint at the method. Human labels remain blank. Resolve disagreements before interpreting preference wins.

## A19 decision

Run a controlled offline comparison on these same cases. Hold the pool, two slots and both budgets fixed. Compare keyword overlap with a selector rewarding previously uncovered question terms. Cross both with standard eviction and a rule protecting the last occurrence of each matched question term. Include original paired retrieval and A17 learned selection as controls. Use annotations only for scoring.

Track complete sets gained and lost per question, prior marks evicted, tokens and lookup time. Advance only if coverage beats both compact controls without increasing lost prior marks. Freeze the winner before testing answer accuracy and abstention on fresh histories. If selection stalls, evaluate wider candidate discovery separately on the three pool misses.

## Reproduce locally with A17 caches

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/evidence_ceiling.py
venv/Scripts/python.exe experiments/archive_memory/transfer_review.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

All 127 offline tests passed, including [four new checks](../../tests/test_evidence_ceiling.py).

## A19 completed

[Selection and source retention results](source-retention/README.md) show a best result of 29/42 complete sets versus 31/42 for both A17 compact controls. No variant advances. A20 will test broader candidate discovery offline.

## A20 completed

[Candidate discovery results](candidate-discovery/README.md) show that both planned expansions stayed at 38/42 complete evidence sets with perfect selection. Deeper lexical search reached 39/42 in an exploratory check. A21 will isolate eviction using the recovered rankings.

## A21 completed

[Fixed-choice eviction](fixed-eviction/README.md) reproduced all 42 A17 keyword contexts. Strict source retention stayed at 31 complete sets. Perfect retention could reach 32. A22 will separate pair ranking from message choice.

## A22 completed

[Pair and message selection](pair-attribution/README.md) found that all six recoverable evidence gaps require different pairs. Three also require a different message choice. A23 will test whether individual message scores improve pair ranking.

## A23 completed

[Message-based pair ranking](message-ranking/README.md) tested six combinations. Whole-pair ranking with keyword selection retained the most marks. No method exceeded 31 complete sets. A24 will test the effect of speaker role.

## A24 completed

[Speaker-aware ranking](speaker-ranking/README.md) raised top-five clue retrieval from 9 to 13 of 22. One preference gain and one knowledge-update loss left 31/42 complete sets. A25 will test whether message selection should follow the ranking speaker.

## A25 completed

[User-first selection](user-first/README.md) with user ranking reached 32/42 complete sets and two prior marks lost. It cleared the development threshold by one question. A26 should test this frozen comparison on fresh histories and check assistant recovery.

## A26 completed

[Fresh transfer and assistant recovery](fresh-user-transfer/README.md) showed 35/42 complete sets versus 33/42. In a separate stress test user-first recovered zero of 21 displaced assistant marks versus 16 for the control. Test a speaker fallback before rollout.

## A27 completed

[Query-only speaker routing](speaker-routing/README.md) kept 35/42 complete sets and recovered 13/21 displaced assistant marks. A post-hoc follow-up rule reached 16/21. A28 should test both on different wording.

## A28 completed

[Paraphrase robustness](routing-robustness/README.md) exposed route-dependent losses. Enhanced assistant recovery fell from 5/6 to 3/6 after rewriting. A29 should keep both speakers eligible during selection.

## A29 completed

[Soft speaker selection](soft-speaker/README.md) recovered 5/6 displaced clues under both phrasings but achieved 34/42 primary completions and 15/21 assistant recoveries. The no-bonus variant retained identical evidence. A30 should separate pair relevance from message cost.

## A30 completed

[Pair relevance and token cost](pair-cost/README.md) showed that the parent-score variants chose the shorter companion in all 21 assistant recovery opportunities. Doubling the cost penalty reduced individual-message recovery from 15 to 12. A31 should test allowing both members of one pair.

## A31 completed

[Same-pair selection](companions/README.md) raised displaced assistant recovery to 18/21 and matched recovery to 6/6 under both phrasings. Primary completeness remained 34/42 and two incoming user clues were lost. A32 should test selective replacement from a user-first base.

## A32 completed

[Selective companion recovery](selective-companion/README.md) met the development thresholds with 35/42 complete sets, two prior marks lost, 16/21 assistant recoveries and 5/6 under both phrasings. One incoming user clue was displaced. A33 should independently validate the frozen policy.

## A33 completed

[Independent validation](independent-validation/README.md) tied user-first on all 20 fresh multi-session questions. A32 recovered 9/24 deliberately displaced addresses versus A31’s 20/24. A34 should test second-slot competition without requiring both turns to rank in the top two.

## A34 completed

[Independent second-slot competition](second-slot/README.md) passed the frozen development checks. Full-pool replies recovered 20/24 targeted addresses versus 10/24 for siblings. Two incoming user clues were displaced on the earlier primary set. A35 should measure the ceiling for adaptive slot counts.

## A35 completed

[Adaptive slots](slot-budget/README.md) improved multi-session coverage from 12/20 to 13/20 and restored one displaced primary clue. Four slots added no further marks. A36 should test third-message ranking and abstention at the same budgets.

## A36 completed

[Third-message selection](third-message/README.md) tied A35 at best. Skipping low-novelty messages saved 1.17% of multi reader tokens but reduced complete cases from 13 to 12. Keep A35 and test whole-pair relevance for scoring in A37.

## A37 completed

[Pair-aware ranking](pair-context/README.md) raised multi-session coverage from 13/20 to 14/20 without losing marked evidence. Only two cases had competing feasible messages with different labels. A38 should validate the equal-weight blend on unused multi-session questions.

## A38 completed

[Fresh pair-ranking validation](pair-transfer/README.md) tied A35 at 41/64 complete and 132/173 marks. The fixed third-message ceiling was 41 complete. Reconsidering earlier choices with labels allowed 52. A39 should test whether to evict prior evidence.

## A39 completed

[Replacement decisions](replacement/README.md) preserved all 19 initial completions and reached 42/64, but recovered 130 marks versus A35’s 132. The score threshold did not improve evidence coverage. A40 should choose incoming messages and the outgoing pair together.

## A40 completed

[Joint selection and eviction](joint-replacement/README.md) reached 45/64 complete and 137/173 marks with one prior mark lost. It fixed four of A39’s five feasible misses. A41 should validate the frozen net relevance policy on unused question families.

## A41 completed

[Joint selection transfer](joint-transfer/README.md) matched A39 at 18/20 temporal and 20/20 knowledge-update completions. A40 retained one additional partial mark at about half a second more packing time. A42 should test wider user proposals and session neighbors.

## A42 completed

[Wider proposals and neighbors](wider-proposals/README.md) raised feasible temporal coverage to 20/20. Selection stayed at 18/20 temporal and 20/20 updates. A43 should test scoring nearby messages together.

## A43 completed

[Contextual scoring](contextual-pairs/README.md) tied independent scoring on temporal and update evidence but lost two multi-session completions. The eight-user control reached 47/64 multi-session completions. A44 should test mixed-speaker shortlists to restore assistant recall.

## A44 completed

[Speaker shortlists](speaker-shortlists/README.md) recovered 18/21 displaced replies using the original mixed pool, but multi-session coverage fell from 48/64 with users alone to 45/64. A45 should test conditional admission of replies.

## A45 completed

[Conditional reply admission](conditional-reply/README.md) reached 48/64 multi-session completions and 18/21 displaced replies. The same rule fell from 6/6 to 5/6 under paraphrasing and preserved 29/30 ordinary assistant contexts. A46 should test robustness to indirect wording.

## A46 completed

[Indirect wording](indirect-wording/README.md) dropped conditional recovery from 7/9 to 2/9 matched missing replies. Mixed retained 7/9. Both fixed controls lost two personal completions after retrieval was rebuilt. A47 should test soft speaker preferences with both speakers eligible.

## A47 completed

[Soft speaker preferences](soft-shortlist/README.md) left multi-session coverage at 45/64 with a score bonus. Rank preference gained one completion but lost five displaced replies during packing. A48 should check feasibility, then test incoming user coverage and prior evidence protection separately.

## A48 completed

[Packing feasibility](packing-ceiling/README.md) put the fixed mixed shortlist ceiling at 49/64 multi-session completions, up from 45/64. Two repairs can keep the original eviction. Two require changing the incoming messages and the eviction together. B1 is next.

## Experiment rotation

Continue A after each experiment on another track. Alternate B and C in those intervening slots. Keep the existing A numbering. The sequence below supersedes the earlier proposal to run all the B experiments together.

| Order | Track | Question |
|---|---|---|
| 1 | [A48 · Packing feasibility](packing-ceiling/README.md) | How many mixed-ranking misses can be repaired under the existing limits? |
| 2 | **B1 · Fact updates** | On histories with explicit changes, corrections and retractions, when does a Mem0-inspired current view give stale answers? Compare paired retrieval and versioned facts with the same questions. |
| 3 | A49 · Incoming evidence | Which feasible A48 misses can we repair without losing assistant evidence? |
| 4 | C1 · Linked memory | Do one-hop links between fixed notes improve multi-session recall over independent notes at equal candidate and reader budgets? Keep source links in both conditions. |
| 5 | A50 · Eviction | Can we keep useful prior messages while adding new evidence? |
| 6 | B2 · Personal wiki | Does replaying fact changes preserve the same current view as rebuilding it? Measure write cost, stored bytes and historical accuracy. |
| 7 | A51 · Combined packing | Do the changes in A49 and A50 work together on unseen wording? |
| 8 | C2 · Active lookup | Does one reader-requested lookup beat an automatic second pass at the same total token budget? |

B covers fact formation and change history. C covers associations and agent-directed access. These labels organize the [paper directions](paper-directions.md). All entries after A48 are proposals. Revise each design using the preceding results and keep the rotation. Use separate metrics for evidence coverage, answer accuracy and systems cost.
