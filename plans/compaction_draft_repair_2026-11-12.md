# Repeated compaction overshoot after tolerance

Run `50b659b0-bb2b-40ce-a6ed-8b2fd052f9d0` retained two failed conversations.
The saved provider responses were complete (`finish_reason=stop`), not truncated
or transport failures:

| Sample | Target | 5% allowance | Requested tokens by attempt | Returned tokens |
| --- | ---: | ---: | --- | --- |
| conv-42 | 4796 | 5035 | 4316, 2919, 2070 | 5954, 5678, 5664 |
| conv-48 | 4773 | 5011 | 4295, 2987, 2214 | 5764, 5407, 5762 |

All retries regenerated from the same original conversation. The prompt kept
showing the larger nominal target and accepted ceiling while asking for a lower
goal. Outputs remained nearly the same size, and conv-48's third attempt grew.
The 5% tolerance worked as implemented, but could not address this failure mode.
The individual question errors were ingestion-blocked cases, not independent
answer-model failures.

## Change

Within the existing three total attempts, a complete over-budget draft now becomes
the input to a rewrite operation. Retries select the smallest complete candidate,
preserve facts/attribution/uncertainty, request terse notes and deduplication, and
remove decorative Markdown rather than asking for another long summary of the
original conversation. They specify one reduced token goal plus a character goal
derived from the candidate's measured ratio, without presenting the larger
nominal or acceptance limits as competing generation targets.

The original source remains archived as the event's lineage. Every retry records
the exact input-candidate reference, full request input, measured draft tokens,
and requested character count. Incomplete/non-text/empty responses are never
repair sources. A larger new draft never replaces a smaller earlier candidate.
Inputs are checked against the provider envelope before a call is sent.

The target, 5% tolerance, three-attempt limit, output cap, cancellation,
transactional rollback and durability handling remain. Exhaustion still fails
explicitly; no output is sliced and no oversize candidate is silently accepted.
Successful frozen states remain resumable across the exact audited source change.
Failed ingestion still rebuilds on resume; this change reuses drafts within a
single compaction operation, not partial historical ingestion.

## Verification scope

Offline tests model source-regeneration ignoring length instructions but draft
editing honoring a character goal. They cover shortest-draft selection when a
later candidate grows, exclusion of truncated output, exact candidate provenance,
token costs, tolerance boundaries, rollback and resume. This verifies the code
path; it does not establish live-model compliance or semantic fidelity. No paid
provider request or saved-run modification is part of this verification.

All **396 offline tests passed** with exit code 0, and `git diff --check` passed.
A read-only resume construction of the actual saved run retained eight successful
memory builds and 80 judged answers. Live-model success has not been established
by this offline verification.
