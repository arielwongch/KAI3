# Which corrections deserve the next review?

**Keep FIFO as the control.** Prioritizing apparently active changes recovered more reads overall, but broke 17 historical reads that FIFO got right. It failed the [advance rule](protocol.md). The strongest explanation comes from the theatre history. An old correction hidden under a temporary override became current again when the override expired.

## Four new histories

All arms spent eight reviews across the [new cases](histories.json). Each history contributed 12 days × two fields. A current hit requires the right value, effective date and source after that day's service. A historical hit requires the same match on replay after the final turn. Missing values match when both journals have no record.

| Writer and service order | Perfect current /96 | Perfect historical /96 | Failed second review, current /96 | Failed second review, historical /96 |
|---|---:|---:|---:|---:|
| Original FIFO | 50 | 65 | 48 | 48 |
| Original active first | 54 | 60 | 48 | 48 |
| Extended FIFO | 52 | 67 | 50 | 50 |
| Extended active first | 64 | 77 | 50 | 50 |

The extended writer parsed seven of nine scheduled changes, up from five, and directly suppressed two of three cancelled sources, up from zero. The latter metric measures automatic handling before service. Review requests fell from 16 to 12. Two unclear cancellation requests were held for clarification, one with competing sources and one after activation. The writer still missed “Beginning on day 11” and “will become Flint on day 12”. The latter change was later cancelled with “Scratch that plan”, which it also missed. Correct reads can hide two missed events.

The active policy selects the earliest queued request that could still determine its field given visible dates, writes and newer requests. It falls back to FIFO. The first service was identical in each comparison. Only the second, on day nine, could change. When that review always failed, the advantage vanished by design. Real review accuracy remains unmeasured.

### Extended writer, perfect review

| History | Day 9 source, FIFO to active | Current gains / losses | Historical gains / losses |
|---|---|---:|---:|
| Marina | 4 to 6 | 4 / 0 | 7 / 2 |
| Theatre | 3 to 5 | 2 / 2 | 6 / 7 |
| Clinic | 4 to 7 | 4 / 0 | 6 / 4 |
| Archive | 4 to 5 | 4 / 0 | 8 / 4 |
| **Total** | | **14 / 2** | **27 / 17** |

Theatre's temporary prop key covered days 8–10. Active review prioritized the stage pass on day 9. FIFO repaired the underlying prop key, recovering days 3–7 retrospectively and days 11–12 after expiry. Even the marina's superseded correction mattered for days 4–5. With the original writer, an unrecognized cancellation could itself occupy the active slot. Prioritization relies on the writer understanding what a request means.

The two [round 10 development histories](../schedules/histories.json) are separate. With perfect service, active first improved current reads from 35 to 40/48 and historical reads from 39 to 44/48, losing four historical hits in the process.

## Next test

Estimate the days each pending correction could affect, including known expirations and uncovered past intervals. Compare that estimate against FIFO and active first at the same cost. Vary which service fails. Ask a separate author for additional cancellation wording. These four synthetic histories were designed by the rule author and share a service schedule. Their 96 field-day checks are correlated.

## Replay

Run `python -m experiments.fact_memory.ReviewPriority` from the repository root. The [runner](../../../experiments/fact_memory/ReviewPriority.py) verifies input hashes and writes [per-history service traces and paired outcomes](results.json). Perfect review substitutes the flagged source's annotation, including any cancellation target. No future labels enter the scheduling decision. With `src` and `tests` on PYTHONPATH, run `python -m unittest test_review_priority test_scheduled_changes`. All ten tests passed, including the legacy FIFO comparison.
