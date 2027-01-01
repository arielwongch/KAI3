# B6 | Does the withdrawal apply to the stored field?

29 December 2026 · Synthetic CPU-only experiment

**The frozen B6 writer failed the regression check.** Binding a withdrawal to its subject or object recovered 100 supported reads per new group, but the review rule also suppressed clear corrections. Keep those corrections automatic in the next test. Delayed review helped only after the writer discarded most unrelated flags.

## Automatic writes

We froze the [protocol](protocol.md), [writer](../../../experiments/fact_memory/FieldChanges.py), [scorer and histories](../../../experiments/fact_memory/ReviewQueue.py) and [hashes](freeze.json) before scoring. Each group crosses four field names with four scripts. Each history has 24 turns and two fields checked after each turn. Noise changes seven non-actions, preserving intended writes and their timing. A supported read matches the value, source and effective day, including an explicit withdrawal or an untouched field.

| Group, counted separately | Writer | Supported / 768 | Stale at withdrawal | Stale during withdrawal | Mistaken erasures |
|---|---|---:|---:|---:|---:|
| New clean or noisy | B5 | 528 | 48/48 | 176/176 | 0 |
| New clean or noisy | B6 | 628 | 20/48 | 76/176 | 0 |
| Older B5 clean or noisy | B5 | 680 | 12/32 | 24/64 | 0 |
| Older B5 clean or noisy | B6 | 656 | 0/32 | 0/64 | 0 |

B6 matches the whole assertion, including the field boundary. “I retired my museum pass holder” leaves the pass alone. “My museum pass is no more” withdraws the pass instead of recording “no more” as its name. All 16 withdrawals on turn 6 worked. Twelve later withdrawals triggered review only, including “I turned in my museum pass.” Eight went unflagged, including “I cut up my museum pass for good” and “I won't be using my museum pass ever again.” Flag scheduling cannot recover those eight.

On the old histories B6 restored 24 reads through better withdrawals but lost 48 by routing 12 clear amendments to review. “Revise my studio pass to Dune” was already handled by B5. The broader B6 rule took precedence and left the prior value in place. This cost exceeded the benefit.

## Simulated review at the same budget

No live reviewer participated. These scenarios replace a selected turn with its exact reference at service time. Each history gets one credit on turns 1, 9 and 17 with carryover. Immediate service drops unaffordable flags. FIFO retains them in arrival order. Earlier scores stay fixed. A review is useful only when it restores a current read that day.

| New group | Writer | Service | Reviews | Errors reviewed | Useful | Delayed | Supported / 768 | Stale reads / 176 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Clean | B5 | Immediate | 36 | 36 | 36 | 0 | 600 | 168 |
| Clean | B5 | FIFO | 40 | 40 | 32 | 16 | 584 | 168 |
| Clean | B6 | Immediate | 32 | 32 | 32 | 0 | 692 | 76 |
| Clean | B6 | FIFO | 44 | 44 | 44 | 12 | 728 | 40 |
| Noise | B5 | Immediate | 48 | 4 | 4 | 0 | 536 | 176 |
| Noise | B5 | FIFO | 48 | 16 | 0 | 32 | 528 | 176 |
| Noise | B6 | Immediate | 48 | 28 | 28 | 0 | 684 | 76 |
| Noise | B6 | FIFO | 48 | 40 | 36 | 12 | 708 | 52 |

In noise B6 reduced harmless flags from 108 to 20, retaining all 44 error flags by count. Eight useful delayed withdrawals recovered three reads each between service on turn 17 and reinstatement on turn 20. Turn 15 itself still showed stale data. In another four histories, “over the desk” consumed a credit and FIFO later reviewed a correction already superseded by a withdrawal. The queue helped B6 but harmed B5. The clean comparison uses different numbers of credits. Both noisy comparisons spend the full budget.

## Audit and follow-up

A separate reconstruction from [9,216 turn records](cases.csv) checked the prefix budget, exact reads, stale fields and absence of spurious removals against the [summary](summary.csv). The scorer omits counters that never fire. All 13 B5 and B6 tests passed, including delayed review after a newer value. The trace records the serviced source on the service day. Replacing its automatic writes with its reference from then on reconstructs each simulated history.

After inspecting the regression, a [diagnostic change](../../../experiments/fact_memory/AmendmentGuard.py) preserved B5 direct amendments before applying B6. It raised automatic reads from 656 to **704/768** on each older replay and left both new groups at 628/768. [These results](posthoc.csv) reuse the scripts that exposed the bug. They require independent validation.

**Next** freeze the amendment guard and compare FIFO with skipping superseded requests. Include independently written corrections, spatial “over”, compatibility complaints, permanent versus temporary disuse and late reinstatement. Test whether skipping work still helps when review is imperfect. The present author wrote both patterns and fixtures. Four script families with repeated field names cannot establish transfer to natural dialogue.

## Reproduce from the repository root

The normal run verifies the existing freeze. The initial run used `--freeze` separately before scoring.

```powershell
venv/Scripts/python.exe -m experiments.fact_memory.ReviewQueue
venv/Scripts/python.exe -m experiments.fact_memory.AmendmentGuard
$env:PYTHONPATH = "tests"
venv/Scripts/python.exe -m unittest test_b6_review test_b5_review
```
