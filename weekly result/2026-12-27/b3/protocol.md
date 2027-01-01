# B3 | Frozen design

27 December 2026. Fix the parser, thresholds and scoring before running the evaluation. This is a controlled synthetic challenge, with no borrowed evaluation labels for training.

## Comparison

1. Run B2's original single-change parser unchanged.
2. Permit distinct clauses in a single user turn. Recognize additional correction, withdrawal, date and replacement forms, including the B2 failures. Restrict the new patterns to a list of supported fields. The parser receives no expected values or question text.
3. Apply the same parser with explicit protections against conditional, uncertain, negative and reported language. Do not process future effective dates. The controlled field names are public to both new variants.

Preserve source turn, effective day and clause order. A deletion is a journaled withdrawal. A later explicit reassertion can restore a withdrawn fact. Read the latest eligible record by effective time, breaking ties by source time then clause position. Use the same read function on all three output streams. Compare to reference writes and replay B2 histories as regression checks.

## Evaluation

Write a fresh fixed suite of histories with new fields, explicit backdating, multi-change turns, reversals, withdrawals and no-write negatives. Annotate intended changes by hand before measuring. Compare exact change extraction, including source identity and date, false writes on negatives, unsupported current assertions after withdrawals, and answer fidelity after every prefix. Require at least 90% exact correction and withdrawal recall separately, zero spurious writes on no-write controls, at least 90% source-supported answers and no stale assertions at withdrawals to advance the guarded method. Compare the date-filtered B2 fixtures separately. Publish case-level outputs and input and parser fingerprints. No model calls. Template reuse limits independence and does not measure performance on natural conversations.
