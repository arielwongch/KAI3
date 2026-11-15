# Compaction flow consistency audit — 2026-11-15

Scope: the current working tree, including the tokenizer, generation-budget,
retry-counter and disk-cancellation repairs already made in this session. The
active benchmark was observed read-only; it was not stopped, restarted or
modified. No paid provider requests were made by this audit.

This is a source review of every compaction entry point and its state
transitions, backed by offline tests. It is not a guarantee about every possible
remote-provider response, operating-system failure or thread interleaving.

## Flow coverage

| Flow | Invariants checked | Evidence |
| --- | --- | --- |
| Factory, benchmark, browser and terminal configuration | Valid finite percentage; positive integer limits; unsupported controls rejected; source limit applies only to one-shot mode | Compaction, mechanism-consistency, frontend-state tests; source review |
| Empty and 100% compaction | No summarizer call; original text preserved | Compaction tests |
| One-shot ingestion | Complete chronological source, optional latest-N scope, one compaction before QA; questions never sent to compressor | Compaction and experiment-recording tests |
| Repeated threshold write | Stage compaction and incoming turn; count blank-line separators; commit only a valid complete result | Retry matrix and compaction transaction tests |
| Oversized first/combined entry | Apply the smaller of token allowance and trigger; rollback both staged compactions on failure | Retry matrix and oversized-append tests |
| Provider output | Distinguish complete, oversized, length-truncated, empty and other incomplete outputs | Retry matrix and compaction validation tests |
| Retry budgets | At most five requests, at most three non-budget failures; reasoning reserve separate from memory allowance; length retries grow generation room | Retry matrix and reasoning-budget tests |
| Draft repair | Reuse shortest complete draft; never repair from an incomplete candidate; preserve exact candidate provenance | Compaction tests and late-cutoff regression |
| Cancellation and provider/checkpoint failure | Preserve original memory/counters; archive received output and known paid usage; reset request context; stop paid work after durability failure | Compaction, recording, resume and worker-lifecycle tests |
| Transaction finalization | No committed event before transaction artifacts exist; failed finalization rolls state and event flags back | Compaction transaction tests |
| Reader | Same tokenizer as active memory; complete context or explicit budget error; no secondary packing or retrieval-k | Compaction and context-budget tests |
| Chat | Serialize writes/manual compaction; preserve paid answer after memory-write failure; block next turn until pending write is retried; export archived diagnostics | Chat-concurrency, workflow, compaction and recording tests |
| Local and detached resume | Identical completed-state eligibility; default provider tokenizer for fresh builds; recorded tokenizer for each frozen legacy memory | Resume-integrity tests, both execution modes |
| Saved answers and judge-only retry | Preserve scored cases and original prediction/context identities; never rebuild frozen memory underneath a paid prediction | Resume-integrity, recovery and recording tests |
| Standalone restore | Validate before changing tokenizer or active state, including failed legacy migrations | Restore failure regression and compaction round-trip tests |
| Disk lifecycle | Cancellation is readable and writable; launch clears old flags; worker lease prevents duplicate resume; interrupted snapshots remain recoverable | Worker-lifecycle, resume and snapshot tests |
| Reporting and evaluation | Separate context size from provider usage; do not aggregate unlike token units; expose tokenizer groups; structural validity is distinct from semantic retention | Compaction-evaluation, context-metrics, comparison and frontend tests |

## Corrections made during this audit

1. Local resume previously selected a legacy global tokenizer when only legacy
   history existed, while a detached worker selected the provider tokenizer.
   Fresh construction now always uses the provider tokenizer. Each reusable
   memory still selects and verifies its own recorded tokenizer.
2. Unrecorded legacy resume could reuse a partial or cancelled artifact with no
   error string. A shared `_prepare_memory_reuse` method now requires explicit
   `formation_complete=true` and no error in both execution modes. It also
   consistently searches historical successful builds.
3. A rejected standalone legacy restore could change the target tokenizer
   before checking options, events or token counts. The tokenizer is now staged
   locally and assigned only after validation succeeds.
4. Reports could sum counts and compute compression ratios across MiniLM and
   DeepSeek events. These totals and ratios are now unavailable when token units
   differ; `by_tokenizer` retains valid group-level measurements.
5. Browser setup, comparison help and the live report still described all
   context counts as MiniLM benchmark tokens. Labels now describe the recorded
   tokenizer and the compaction exception.

The exact source compatibility migrations preserve frozen output and historical
provenance. They do not exempt arbitrary memory or benchmark code edits.

## Verification

- Retry-state test: 1,092 scenarios. Every rejection prefix through five requests
  over `{oversized, length-truncated, empty}` is followed by a possible success
  and exercised in manual, threshold-write and oversized-append paths. An
  independent transition model checks request count, stop conditions, acceptance,
  rollback, depth, commit flags, generation ceiling and request-context cleanup.
- Restore failure regression: options mismatch, token-count mismatch and invalid
  event each preserve the original tokenizer and complete active snapshot.
- Resume regressions compare local and detached execution for single-legacy and
  mixed histories, fresh provider builds, paid-answer preservation and partial
  legacy artifacts.
- All 73 targeted compaction/analysis tests and all 13 resume-integrity tests pass.
- All 47 offline JavaScript frontend/import/comparison tests pass.
- Final full Python suite: all 419 tests passed (241.090 seconds).
- Actual saved-run resume validation passed with eight reusable frozen memories.
  One representative from each saved tokenizer group was restored using locally
  cached, identity-matched tokenizer artifacts. The saved run currently has one
  such group: legacy MiniLM. For `conv-26`, both archive and standalone restore
  reproduced the exact saved snapshot, and the reader accepted its 5,126 tokens.
- Python syntax compilation and `git diff --check` passed.

## Remaining limits

The model can still fail to produce a complete memory within the requested
budget or omit facts. The strict validator will then reject the output and keep
the original memory. Offline tests establish the application's decisions and
state preservation; they do not establish live-model success rates or semantic
fidelity. Already-running workers keep the Python code they loaded at startup;
these corrections apply to newly launched workers and restarted local sessions.
