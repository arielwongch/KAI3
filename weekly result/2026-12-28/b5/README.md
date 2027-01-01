# B5 | Can withdrawal review tolerate incidental language?

28 December 2026 · Synthetic CPU-only pilot · 16 paired histories

**Keep the new withdrawal patterns for further testing. Do not deploy the review rule.** B5 improved automatic source-supported reads from 576 to 680 of 768. In the noisy histories, only eight of 32 admitted turns needed intervention. Even a perfect reviewer of those 32 turns would leave all 12 stale claims in place at withdrawal time.

## Automatic writes

Each history has 24 turns and two fields checked after every turn. The noisy duplicate changes six harmless statements while keeping every intended write identical. Both versions yielded identical automatic totals. Each row below is for one version, with 128 intended writes.

| Writer | Exact writes | Corrections /32 | Withdrawals /32 | Mistaken erasures | Stale at withdrawal /32 | Supported reads /768 |
|---|---:|---:|---:|---:|---:|---:|
| B4 verified | 80 | 0 | 0 | 0 | 32 | 576 |
| B5 | 116 | 16 | 20 | 0 | 12 | 680 |

Support requires matching field value, report source and effective date, including withdrawal source. B5 wrote 120 records, four incorrect. It recognized direct retirement and amendments, but accepted “is no more” as a literal value through B4's fallback. It silently ignored “parted ways with” and flagged “out of use” without withdrawing the value. These three forms accounted for four stale claims each. No live reviewer, model call or reference substitution entered the automatic paths.

## Where the review budget went

One review credit arrives at turns 1, 9 and 17. Unused credits carry forward. An admitted turn consumes one credit immediately. Raw flags are shown as errors / flags, while the queue counts only actual admissions. Each oracle column assumes the reference operations replace the entire admitted turn before continuing. These are upper bounds for those fixed decisions.

| Inputs | Writer and queue | Raw flag precision | Admitted precision | Errors caught / all | Oracle support /768 | Oracle stale /32 |
|---|---|---:|---:|---:|---:|---:|
| Clean | B4 | 28/28 | 28/28 | 28/64 | 680 | 28 |
| Clean | B5 writes, B4 flags | 12/28 | 12/28 | 12/28 | 728 | 12 |
| Clean | B5 | 20/20 | 16/16 | 16/28 | 736 | 8 |
| Noisy | B4 | 28/124 | 0/48 | 0/64 | 576 | 32 |
| Noisy | B5 writes, B4 flags | 12/124 | 0/48 | 0/28 | 680 | 12 |
| Noisy | B5 | 20/52 | 8/32 | 8/28 | 712 | 12 |

The B4 queue comparison uses the same tighter B5 budget. B5 suppressed four of six incidental triggers per history. The printer that “stopped” near a field and the “wrong font” still raised false alarms. A separate test exposed the same issue with spatial “over.” The frozen parser was left unchanged. Immediate admission also leaves later credits idle after important earlier requests were denied. In this simulation declined requests never retry.

**Both gates failed.** Automatic support was 88.5%, withdrawal recall 62.5% and correction recall 50%, all below 90%. Noisy admitted precision was 25% against a target of 75%. The queue caught 28.6% of errors against 50%. Perfect review outperformed the old flags on identical writes, but the absolute criteria remain unmet.

## Limits and next test

On the separate earlier B4 regression fixtures, B5 reached 608/640 supported reads with zero stale claims versus B4's 544/640 with 12 stale. Prior wording informed the changes. The new fixtures use four known fields crossed with four wording variants. The same author designed parser and templates. Repeated prefix reads, paired variants and template reuse are dependent observations. Generalization to natural conversations is unknown.

Test whether the withdrawal cue actually governs the field. Compare immediate admission with a bounded pending queue that can reconsider skipped requests. Measure the delay before a stale claim is corrected and include a blinded human or model review arm before projecting real gains.

## Reproduction

The [protocol](protocol.md), source and fixture [fingerprints](freeze.json) were fixed before scoring. The audit rechecks hashes. All 20 focused tests passed, and an independent replay of the saved 3,264 plans reproduced the nine summary rows for automatic and oracle support, stale counts and queue outcomes.

~~~powershell
venv/Scripts/python.exe -m experiments.fact_memory.WithdrawalAudit
$env:PYTHONPATH='tests'
venv/Scripts/python.exe -m unittest test_b5_review test_b4_verification test_b3_updates
~~~

[Summary](summary.csv) · [Per-turn plans](cases.csv) · [Policy](../../../experiments/fact_memory/WithdrawalReview.py) · [Audit](../../../experiments/fact_memory/WithdrawalAudit.py) · [Tests](../../../tests/test_b5_review.py)
