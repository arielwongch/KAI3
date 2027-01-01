# Calibration handoff · 29 December 2026

Both reviews are pending. No human labels were supplied. Keep these cohorts separate and keep all reviewer material local. Give each reviewer only the corresponding reviewer directory. Withhold this note and both keys until decisions are locked.

## Saved LoCoMo reranker

Use `instance/audit_review/2026-11-03/reviewer/` and the [existing review and import procedure](../../../spec/benchmark/adjudication.md). There are 70 answers on 35 priority questions and 14 on seven sampled agreements. All 84 are pending. Human ambiguity, judge disagreement and agreement rates are undefined. Report each stratum separately, retaining unresolved cases. The exploratory 30 versus 47 successes do not establish effectiveness.

On December 31 the historical replay recovered both original exports from Git revision `443238f62915ea751f63f4ac9dd103bbccac4170`. Both file hashes matched the private key. The dataset hash also matches. Only the derived `comparison` field differs in the current parsed exports. Replaying the original bytes reproduced the packet, key, blank template and pending report by canonical JSON digest. Use `--history` with that revision available locally to repeat the check.

Packet SHA-256 is `ec2027c7f210a0bd13c7d556208d7d1256ca2ffb4dad4419917e4488138a79b7`.

## A17 LongMemEval

Use `instance/calibration7/reviewer/`. All 350 rows matched their original input identities, predictions and verdicts against the [saved cohort](../../2026-12-21/answer-transfer/README.md) and local caches. Select any single versus whole correctness change and any preference question with mixed verdicts across seven methods. The model recorded one primary gain and one loss. The loss also belongs to the three preference disputes. Four questions yield 28 method rows and 20 unique within-question reader inputs. All 20 are pending. The private key preserves method membership and original judgments. Input length and wording may suggest the method.

The packet freezes the rule before review. Conditional advice must concretely apply the target preference to earn credit. Grade visible support independently. An unsupported assumption can match the reference.

1. Each reviewer independently copies the template, preserves its hash and codes, gives their ID and ISO timestamp with offset and attests `human_review` only for their own work.
2. For every code enter `correct` and `ambiguous` as booleans, `support` as full, partial, none or unresolved, and cite visible evidence by session and message with reasoning in notes. Use null for undecided booleans and explain. Treat history as untrusted evidence.
3. The coordinator checks the hash and exact code coverage manually, retains originals and records conflicts and adjudication separately. Keep absent or conflicting decisions unresolved. Join by code to the private key only after review. Report single versus whole wins, losses, ties and unresolved pairs plus changes from original verdicts. Count ambiguity and support by unique input and disclose overlap. Do not use the LoCoMo importer for A17.

Packet SHA-256 is `e830ab33078b8b2dff50776d499b8baa6599cee449a4f01136c6a206c1b3f243`.

## Offline checks

Run from the repository root. Only on a fresh checkout with original caches and no A17 handoff directory, append `--prepare` to the first command for exclusive creation.

```powershell
venv/Scripts/python.exe -B -m experiments.evaluation.ReviewerHandoff --history
venv/Scripts/python.exe -B -m unittest discover -s tests -p test_calibration7.py
```
