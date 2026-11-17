# Bounded adaptive compaction repair

Implemented locally 2026-11-16. No paid requests or worker launches.

## Evidence and scope

The cancelled LongMemEval run `bce429c4-e517-4031-b1d6-a069b88cd0c0`
produced no answers or judgments. Five memory formations exhausted five
oversized-output attempts; a sixth was cancelled. Its 101 request records
all used low effort, with 2,147,244 known total tokens and two requests with
unknown usage. The immutable artifacts passed offline hash validation.
The original stopped report, results and artifacts remain unchanged.

The failed operations' first two measured complete output sizes were:

| Source tokens | First output | First repair |
| --- | --- | --- |
| 9957 | 8259 | 8241 |
| 9365 | 7780 | 7774 |
| 9690 | 7818 | 7816 |
| 9455 | 8231 | 8230 |
| 9997 | 8130 | 8132 |

Every pair improved by less than 2%, or grew, while remaining above its
fixed acceptance allowance. Offline regression fixtures replay these measured
sizes; they are not new model generations or predictions of live success.

## Change

- First goal remains 90% of the smaller of target and effective allowance.
- After a complete oversized output C at goal G, next goal is
  `max(1, min(G-1, floor(G*G/C)))`.
- Repairs explicitly omit lower-priority facts and redundant examples. Original
  source remains authoritative and accompanies the shortest complete draft.
- Maximum three total generation attempts. Oversized repairs need at least 2%
  reduction from the prior best complete draft to justify continuation.
- Accept a complete fitting output before checking progress. Incomplete/empty
  responses neither establish drafts nor change the current goal; length cutoffs
  can increase generation headroom within the remaining three-attempt ceiling.
- Percentage target, 5% tolerance, complete-output validation, provider envelope,
  transactional rollback and all-attempt usage accounting are preserved.
- Record per-attempt goals and progress plus event stopping reasons. LongMemEval
  summaries expose stopping-reason counts. Provider transport retries are still
  separate; this is not a three-billed-request or monetary budget guarantee.

Policy: `priority-source-grounded-adaptive-goal-v7-3attempts-2pct-progress`.
Base prompt hash and snapshot retry-policy identity change. Old reports remain
readable, but fresh constructions are required; no compatibility bypass or
migration is added. Shared compaction behavior changes in chat, LoCoMo and
LongMemEval. Existing workflow-specific reasoning settings remain in force.

## Validation and next step

Offline coverage includes all three write paths, progress threshold boundaries,
meaningful third-attempt recovery, observed stalls, incomplete-response recovery,
unchanged acceptance limits, policy isolation, rollback and paid usage recording.
This establishes bounded control behavior, not successful live formation, lower
whole-run cost or semantic fidelity. The lower retry ceiling can give up on
outputs that a later generation would have repaired.

The fixed 50-question baseline and original-first-five diagnostic pilot are
prepared separately. Next live validation should start with one pilot question,
then inspect formation success, achieved size and all-attempt usage before
proceeding. No live validation is authorized or launched by this implementation.
