# B4 | Can a writer flag its own mistakes?

28 December 2026 · Offline synthetic pilot · 16 histories, 320 turns, 640 reads per method

**Keep verification as a research control. Automatic writes failed the acceptance test.** The verifier improved supported reads from 336 to 544 of 640 and made zero mistaken erasures. It still missed 20 of 32 corrections and 12 of 32 withdrawals. A small review queue captured several high-impact mistakes but overlooked eight withdrawals entirely.

## Results

| Writer | Exact changes /160 | Corrections /32 | Withdrawals /32 | Mistaken erasures | Stale at withdrawal /32 | Supported reads /640 |
|---|---:|---:|---:|---:|---:|---:|
| B3 guarded | 68 | 4 | 0 | 0 | 32 | 336 |
| Accept all proposals | 144 | 28 | 20 | 48 | 8 | 444 |
| B4 verified, no review | 128 | 12 | 20 | 0 | 12 | 544 |
| Perfect resolution of 24 flagged turns | 152 | 32 | 24 | 0 | 8 | 628 |
| Perfect resolution of 24 random turns, mean | 131.9 | 14.6 | 21.3 | 0 | 10.7 | 556.1 |

A supported read matches value, field, report source and effective date, including the source of a withdrawal. A field never asserted in either history also counts as a match. We query the current state of both fields after each turn. Exact changes count matches among intended writes. Spurious changes receive separate counts.

- **Why automatic verification helped.** All 128 accepted writes had the correct source, effective date and value. The proposal-only policy matched 144 intended writes but also wrote on 112 of 176 negative turns. All its emitted records passed a literal field/value span check. Text overlap cannot establish intent. In particular, the proposal rule treated “Please don't delete my parcel alias” as a deletion. Earlier erroneous removals can make the stale count alone look misleadingly good.
- **What still failed.** The verifier caught 37.5% of corrections and 62.5% of withdrawals. It deferred corrections such as “Please amend my parcel alias to Glacier” and ignored unfamiliar cancellations such as “My parcel alias has lapsed.” It reached 85% supported reads and a 32.5 percentage point improvement over B3 on the same fixtures. The [predeclared requirements](../../2026-12-27/b4/protocol.md) also demanded 90% recall for both operations and no stale values. On the separate original B3 replay, supported reads improved from 536 to 612 of 640. Stale values stayed at eight.
- **What review could fix.** Of 32 automatic error turns, 24 were flagged. Every flagged turn in this set was an error. The budget allowed all 24 reviews, 7.5% of all turns. Resolving every flag correctly would reach 98.1% supported reads. The equal-volume random reference averaged 556.1 of 640 across 32 seeds, ranging from 545 to 573. Review is simulated by replacing selected turns with reference changes immediately. This upper bound passed the queue criterion. No human or model reviewer was tested. Without resolution the automatic result remains 544.
- **How fragile the queue is.** In a [post-hoc stress check](stress.csv), we replaced two negative turns per history with neutral uses of “off” and “fix.” Flags rose from 24 to 56, with only 24 true errors. Precision fell to 42.9%. The budget admitted 40 reviews including all 24 errors, giving 60% precision among admitted reviews. Perfect resolution still missed eight withdrawals. This is an intentionally difficult perturbation, with no estimated real-world frequency.

## Design and limits

We froze the verifier and [protocol](../../2026-12-27/b4/protocol.md) on 27 December and finished the evaluation on 28 December. Each history combines one of four target fields with one of four phrasing variants, plus a distractor field. The verifier uses explicit first-person patterns and agreement between extraction rules, with negation, role and uncertainty checks. Its confidence categories are deterministic. The same author designed the templates and patterns. Repeated phrasing across fields and repeated reads of the same state prevent an independent natural-language accuracy estimate.

The bounded queue earns one review credit at the first turn and every four turns thereafter. The random comparator draws the same number of user field mentions per history retrospectively. It uses the full history only to allocate that count. The automatic policy uses only the current turn and known field names. In the [summary](summary.csv), flags and automatic error counts describe the B4 review selector shared across comparisons. No oracle operations feed the automatic paths.

**Next experiment.** Collect independently authored revocations and near misses. Compare an explicit cancellation detector with a source-checking reviewer on the same review budget. Measure silent missed withdrawals, false removals, review latency and actual resolution accuracy. Track cases left unresolved separately.

## Reproduction

Run from the repository root with local Python. No network calls or model inference are needed.

~~~powershell
venv/Scripts/python.exe -m experiments.fact_memory.VerificationAudit
venv/Scripts/python.exe -m experiments.fact_memory.CheckVerification
$env:PYTHONPATH='tests'
venv/Scripts/python.exe -m unittest test_b4_verification test_b3_updates test_b2_wiki
~~~

All 20 focused tests passed. The checker independently replayed 1,600 new-fixture decisions across five policies.

[Verifier](../../../experiments/fact_memory/WriteVerification.py) · [Audit](../../../experiments/fact_memory/VerificationAudit.py) · [Checks](../../../experiments/fact_memory/CheckVerification.py) · [Frozen hashes](freeze.json) · [Turn records](cases.csv) · [Random comparator](random.csv)
