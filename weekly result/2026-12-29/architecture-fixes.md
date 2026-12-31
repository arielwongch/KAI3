# Architecture follow-up | 29 December 2026

**Keep fixed 3,200 as the local LoCoMo reader control.** Start the outstanding human review and make the D6 source audit reproducible in parallel. Keep the original reranker study at its own 2,000-token budget. No change to application defaults is proposed.

## What the full review archive adds

Read all 15 local briefs dated 30 October through 29 December 2026, including the same-day follow-ups. The earlier reviews identify separate evaluation cohorts. Finishing D7a alone would leave the older human calibration work open.

| Priority | Evidence and remaining action | Completion check |
|---|---|---|
| First, saved reranker answers | The [November 3 follow-up](../../reports/architecture-reviews/2026-11-03.md) describes the [existing blinded workflow](../../spec/benchmark/adjudication.md). The local pending report records 42 questions, 84 responses and zero human labels. The packet hash matches the private key, label template and pending report. Give human graders only the reviewer files. | Account for every answer, including ambiguities, judge disagreements and unresolved cases. Report 35 priority questions separately from seven sampled agreements. The saved 30 versus 47 successes remain exploratory. |
| First, separate A17 review | The [December 25 brief](../../reports/architecture-reviews/2026-12-25.md) flags [A17](../2026-12-21/answer-transfer/README.md). Review the primary win and loss and disputed preference cases using the original inputs. Freeze how to grade conditional suggestions before revealing methods. | Publish paired reversals, ambiguity and source support separately from LoCoMo. Retain the original model verdicts. |
| Parallel, compaction fidelity | The [December 6 brief](../../reports/architecture-reviews/2026-12-06.md) found that the prompt study's gains came from planted facts. The [December 20 runs](../2026-12-20/README.md) used the new prompt in both plain compactors. They compared rewrite schedules and did not isolate the prompt change. | Inspect saved outputs for lost older events, dates, negation and qualifiers. Report actual final footprint separately from per-rewrite ratios. To confirm the prompt, compare the archived control with `recent_b` on fresh natural histories including completed events and abstentions, with identical settings. |
| Parallel, export and failure checks | Reconcile the [saved-run inventory](../../reports/saved-run-audit-2026-11-18.md) with locally readable payloads. Distinguish [transport cutoffs](../../reports/architecture-reviews/2026-11-12.md), [length rejection](../../reports/architecture-reviews/2026-11-15.md) and [fact ingestion failures](../../reports/architecture-reviews/2026-11-05.md). Check whether later builds already resolved each case before scheduling work. | Record source identity, retry policy, committed builds, blocked questions, actual usage and unknown usage. Separate resumed mixed-policy builds from controlled runs. Preserve missing exports as unavailable. |
| After calibration, reranker confirmation | Follow the [existing contract](../../plans/reranker_confirmation.md). Verify matching source state and cosine top 50 candidates within each pair and reject duplicate repeats. Compare cosine top 10 with reranked top 10. | Freeze unused questions including abstentions, the repetition and power rationale, and conversation-level uncertainty. Require positive lower bounds for both complete evidence and calibrated correctness before recommending promotion. |

**Avoid duplicate work.** The November 5 review records the fix for unknown usage accounting. Later reviews close A18, A38, B1 and the missing second-search comparison. Retain those results with their original limitations. Defer hybrid expansion until the component controls can be compared on identical memory states with formation and serving costs separated.

## Handoff from the review

The [29 December brief](../../reports/architecture-reviews/2026-12-29.md) describes commit `6e2142d`. [Round 6](README.md) adds local evidence after that snapshot. This plan supersedes the ordering of the proposed next swarm in the weekly summary. Each acceptance criterion below is a proposed development test. Confirm any promising change on unused histories before recommending adoption.

| Review request | Evidence now available | Remaining work |
|---|---|---|
| Separate initial width from a second search | [D4](../2026-12-28/d4/README.md) varied initial width. [D5](../2026-12-28/d5/README.md) actually ran lexical lookup at 3,200. Complete evidence moved from 58/80 to 57/80. The paired F1 change was −0.00147. | Close the missing comparison. The experiment did not establish accuracy equivalence. |
| Audit both missing losses and the gain | [D6](d6/README.md) examined all three changes separately. Both losses retained support elsewhere. The gain linked a breeder to a particular puppy only indirectly. | Have a second reviewer check support against each actual input. Keep the enriched cases separate from sample totals. |
| Isolate selection from discovery | [A54](a54/README.md) held both shortlists fixed. [C6](c6/README.md) compared packing alone and adding targeted retrieval. Neither primary policy improved completion. | Keep controls and use the failure cases below as regression tests. |
| Calibrate correctness | Two assistants agreed on 50/51 distinct sample grades. One assistant reviewed source support. [B6](b6/README.md) uses synthetic histories and simulated review. | Keep both claims provisional. Human calibration and transfer to natural histories remain open. |

## 1. D7a — Make source judgments independently checkable

**Why first.** The [D6 script](../../experiments/evaluation/AnswerReview.py) groups identical answers for reference grading. Its source packet includes only marked text. D6 needed an additional manual search of other visible turns and captions to verify answers. The same answer can be justified by different evidence in different inputs.

- Add a separate D7 audit using the frozen D5 caches. Reconstruct the exact reader text with [D5 replay](../../experiments/reader/SearchAudit.py), including dates, speakers and image captions. Verify the original input hash. Preserve D6 files.
- Keep one blinded correctness code per question, reference and answer. After those labels are locked, assign a separate randomized source-review code per distinct answer **and reader input**. Show the full dated input without method names, retrieval scores or earlier judgments. Record each material claim, its speaker, time, cited IDs and support decision. Keep raw packets local.
- Include all 60 sample method rows and the nine transition rows. Independently grade support, retain both label sets and log disagreements with their resolutions or an explicit unresolved status. Include a separate human calibration pass when available. Do not infer independence from shared-model agreement.
- Test that identical answers with different inputs can have different support, a dropped caption changes the binding, invisible citations fail, and incomplete packets cannot produce a final score. Replay `conv-48-89` for the alternate snake caption, `conv-50-40` for both artists in one turn and `conv-44-18` for an ambiguous link. Include `conv-41-139` for a speaker swap and `conv-44-31` for a plan described as completed.

**Done when** all 69 rows reconcile to frozen inputs, every decision is traceable and reviewer disagreement is explicit. Report full reference matches and fully supported answers separately, with unresolved counts. No fresh answer generation is needed. Defer the proposed shorter-answer experiment until these checks can score it.

## 2. A55 — Use two proposal slots for missing information

In [A53 proposals](../../experiments/retrieval/ContextualDiscovery.py), candidate turns need an anchor in the same session. A54 found that 14 of 19 misses lacked at least one required message in the starting context plus shortlist. Four could be fixed by packing and one could not fit. This diagnosis does not prove the anchor restriction caused all 14.

- Compare four nearby proposals with two nearby plus two found by searching for question terms least represented in the initial context. Search nearby dialogue around matching turns so indirectly worded messages can still qualify. Deduplicate candidates and backfill from the original order.
- Keep the independent message scorer, eight-message shortlist, eviction constraints and 3,200-token cap fixed. Give the new proposals their own cache keyed by candidate IDs and text. Record added search time. Use evidence labels only after selection.
- Report each missing clue at proposal, shortlist, feasible-pack and final-pack stages. Test duplicate hits, no uncovered terms, empty search and deterministic fallback. Replay all 64 cases including the 45 previously complete questions.

**Advance to confirmation** only with more than 45 complete, no lost complete case and at most four new message scores per question. If discovery improves but the extra clues disappear later, use the first stage that drops them to choose the next fix.

## 3. C7 — Allow one event hit to be enough

[C6 orders](../../experiments/event_retrieval/EventPacking.py) detects an event already represented in the prefix, but `choose` still requires two distinct hits. On `2a1811e2` that repeated the covered event and displaced the only missing clue.

- At depth six, compare full-question order, C6's forced pair and a single reservation for the missing side when exactly one event is covered. Preserve full-question order for the remaining slots. Fall back to full order if no useful hit fits. Keep prefix, token cap and scoring fixed. Disable extra event searches for this comparison.
- In a separate comparison vary only candidate depth, for example six versus twelve. Recheck `8c18457d` and `gpt4_4fc4f797`. Neither triggered the old missing-side rule. Test whether the short partners become available. Keep `gpt4_8c8961ae` as a separate ranking failure.
- Test both events covered, neither covered, duplicated hits and over-budget candidates. Assert the prefix survives, final text fits and original chronology is retained.

**Advance to confirmation** only if a policy beats 29/36 with no lost control completions. Recovering the C6 regression alone ties the baseline. Report temporal results separately and record searches and latency.

## 4. B7 — Preserve amendments before changing the queue

The [B6 diagnostic guard](../../experiments/fact_memory/AmendmentGuard.py) restored direct amendments, moving old synthetic groups from 656 to 704 supported reads out of 768. Those same cases exposed the bug.

- Freeze the guard and compare automatic writes against B5 and B6 on independently written histories. Include direct corrections, temporary pauses, permanent retirement, similarly named objects, reinstatement and a correction concerning another field.
- Separately compare [FIFO scheduling](../../experiments/fact_memory/ReviewQueue.py) with skipping a queued request when a newer confirmed write supersedes it for the same field and effective period. Preserve unrelated and historical requests. Base decisions on visible events only. Hold credits fixed at turns 1, 9 and 17.
- Test exact source and effective dates, stale reads, mistaken erasure, delayed corrections and wasted credits. Report automatic results separately from simulated perfect and imperfect review.

**Advance to confirmation** only if the guard preserves earlier direct corrections, creates zero mistaken erasures and improves fresh supported reads over B5 without increasing withdrawal-day staleness. Evaluate queue changes against the same writer and budget. A simulated improvement alone cannot justify live deployment.

## Execution and stop rules

Start D7a with the local caches. A55, C7 and B7 can run in parallel on development fixtures. Before scoring fresh cases, freeze the winning variant, split by history, check prior exposure and document any shared background sessions. If unused histories are unavailable, label results exploratory. Record paired gains and losses, token and call costs, and all excluded cases. Retain the current controls whenever results tie or regress. No production rollout or paid reader run is part of this plan.
