# B3 | Which changes should the wiki accept?

27 December 2026 · Synthetic extraction pilot · CPU only

**Keep source and negation checks. The guarded parser failed the promotion criteria.** It avoided all spurious writes in this fixture and recovered more supported answers than either alternative. It missed eight corrections and eight withdrawals, leaving eight stale assertions at withdrawal time.

## Results

| Method | Exact writes /180 | Corrections /32 | Withdrawals /36 | Reversals /16 | Multi-change turns /36 | False writes on 176 negative turns | Supported reads /640 | Stale at withdrawal /36 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original B2 | 40 | 0 | 0 | 8 | 0 | 32 | 184 | 36 |
| Wider parser | 156 | 28 | 28 | 12 | 32 | 112 | 464 | 4 |
| Guarded parser | 148 | 24 | 28 | 12 | 32 | 0 | 536 | 8 |

Guarded correction recall was 75%, withdrawal recall 77.8% and supported reads 83.8%. Each fell below its 90% target. The guard passed the no-spurious-write target but missed the zero-stale target. The wider parser had four fewer stale values because it had already erased some facts incorrectly. For example, it treated “Don't forget my locker code” as a withdrawal. The later real withdrawal then appeared to work despite having no supporting source.

## What failed

- B2 accepted negative statements such as “My locker code is not Birch” as a literal value of “not Birch”. It produced at most one change per turn. The new parsers keep clause order and allow two updates to one field from the same source.
- Both new parsers failed the comma-only double update. Four of 36 multi-change turns were incomplete. Explicit conjunctions and sentence breaks worked on these examples.
- The guard treated “should be” as uncertainty, losing four corrections that the wider variant got right. Both missed a further four expressed as edits to an earlier entry.
- “Strike ... off the list” and “I don't have ... anymore” were outside the withdrawal grammar. A blanket negative-word filter cannot distinguish denial of an update from withdrawal of an old claim.

## Design and limits

The [protocol](protocol.md) and [parser](../../../experiments/archive_memory/b3_updates.py) were fixed before scoring. The [audit](../../../experiments/archive_memory/b3_audit.py) compares all three variants on 16 new histories, with four target fields crossed with four wording variants. Each history has 20 turns, including a second badge field, backdating, assistant distractors, explicit changes, withdrawals and reversals. Both new methods know the allowed field names. B2 uses its original open-field extraction. The comparison between the two new parsers isolates the combined guards. Prompts and labels share a fixture author. These are repeated synthetic templates with no estimate of natural-language accuracy.

Exact writes require matching field, value, effective date and source. Multi-change success requires the entire ordered event list. After every turn, read the two fields at that cutoff and compare against the reference journal. Supported reads require the right value, source and effective date, including withdrawal records. Matching absence also counts. The guarded method matched 540 values but supported only 536. A bad write can cause multiple subsequent read errors. Negative counts are per turn. Withdrawal counts are per affected field at that turn.

The earlier [B2](../b2/README.md) histories are known development cases. B2 reproduced 384/472 exact writes. Both new methods reached 472/472 there, but the wider one added eight spurious writes. Only the guarded method reproduced all 1,280 reference prefix states. This check does not reuse the B2 question battery. It reads both fields after each turn.

## Next test

Separate explicit revocation from negative or uncertain mentions. Compare a conservative two-step intent check with a review queue for ambiguous updates, retaining the raw turn for later verification. Use previously unseen, independently phrased histories with actual multiple changes. Require correct withdrawal citations and count both stale values and erroneous erasures.

## Reproduction

~~~powershell
venv/Scripts/python.exe experiments/archive_memory/b3_audit.py
$env:PYTHONPATH='tests'
venv/Scripts/python.exe -m unittest test_b3_updates test_b2_wiki
~~~

Twelve focused tests passed. No paid calls or production changes. [Input and code fingerprints](freeze.json) · [Summary](summary.csv) · [New turns, reference changes and emitted records](cases.csv)
