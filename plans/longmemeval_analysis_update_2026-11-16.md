# LongMemEval analysis and comparison update plan

Date: 2026-11-16
Status: proposed; planning only, no runtime changes or provider calls.

## Objective

Turn existing saved evidence into an offline condition-analysis table and
defensible paired comparisons. Connect LongMemEval to compaction/fidelity
analysis before changing compressor behavior or adding algorithms.

The supplied audit's three primary gaps are confirmed in source:

- `LongMemEval.summarize()` reports QA, usage and latency but no compaction
  frequency, retention, depth or retry outcomes.
- `CompactionAnalysis` reads `memories`/`previous_ingestions`;
  `CompactionFidelity` additionally assumes LoCoMo dataset/sample/message fields.
- `LongMemEval.compare()` checks important shared identities but accepts matching
  run IDs, does not require settled execution or declared treatment differences,
  and only compares one repeat.

An additional integration issue is that `tools/compaction_evaluate.py` uses bare
JSON loading, while native saved-run indexes require `BenchmarkStore.read_json`
to hydrate SQLite-backed artifacts.

The audit's specific smoke-report contents were not reverified for this plan.
No completed-run quality or statistical claim is assumed.

## 1. Offline report adapter and condition analysis — first deliverable

Introduce a versioned, read-only analysis view for LongMemEval and existing
LoCoMo reports. Keep protocol validation and source rendering specific to each
benchmark; do not fabricate a LoCoMo report from LongMemEval data.

The view exposes protocol/run/case/build identities, dataset and source hashes,
ordered rendered source, tokenizer identity, final frozen memory, event records,
and artifact resolution. Enumerate events from every build, including failed and
interrupted builds. Deduplicate event copies by run/build/event identity, flag
conflicting copies, and exclude ambiguous records from derived aggregates.

Add an offline analysis command producing versioned JSON plus a flat CSV table.
Start with CLI output, then expose a compact compaction section and analysis
export in the browser. Avoid expensive artifact scans on every status poll or
every provider checkpoint; calculate detailed analysis on demand or cache it by
immutable report identity.

Report these groups with numerator, denominator, missing count and scope:

| Group | Required fields |
| --- | --- |
| Quality | Selected/judged/correct counts, judged accuracy, coverage, confirmed success, per-type and abstention slices |
| Compression | Original rendered-history tokens, ingested-source tokens where a source cap applies, final active tokens, final/source footprint, event retention distribution, depth and operation counts |
| Reliability | Selected-case formation failure/unattempted counts, build outcomes, attempt rejection reasons, retry recovery, rolled-back and committed events |
| Efficiency | All-attempt phase usage, unknown-usage coverage, event/attempt/build/query timing with explicit units |

Define final footprint as final active-memory tokens divided by tokens in the
complete original history rendered with the same tokenizer and separators.
When source caps omit entries, also report final/actually-ingested-source tokens
and omission counts. Never substitute sums of per-message counts for the joined
text count. Keep event retention separate from final footprint and semantic
retention. Failed formations have no successful-final-footprint measurement.

For frozen old reports, use recorded compatible counts or an explicitly requested
matching tokenizer. Missing measurements remain unavailable; offline analysis
must not silently download a tokenizer or make provider calls. Never combine
different tokenizer units into one ratio.

Define retry recovery as operations accepted after at least one rejected
generation divided by operations with a rejected generation. Separately report
whether the accepted operation ultimately committed. Define over-budget rate
over returned, validated generation candidates; list incomplete/empty/provider
errors separately. No-op events are separate from compressor operations.

Acceptance: a synthetic repeated-compaction run with retries, rollback and resume
produces independently calculated counts, with no double-counted event copies;
legacy LoCoMo analysis remains valid; SQLite-backed and self-contained exported
reports yield equivalent analysis.

## 2. Comparison safeguards — before interpreting condition differences

Extend the LongMemEval comparison API and CLI with explicit treatment fields
(`--vary`) and a versioned comparison result containing input report hashes,
run/build identities, changed values, coverage, exclusions and limitations.

- Reject self-comparisons and reused construction identities across arms.
- Require settled run states and reject running/prepared/cancelled/interrupted
  inputs by default. A top-level `completed` flag alone is insufficient: inspect
  case outcomes and scoring coverage too.
- In the default completed comparison, allow final operational failures in the
  selected denominator, but require a valid common-evaluator judgment for every
  saved prediction. Unattempted cases and outstanding judge work are unfinished.
- Permit stopped partial reports only with an explicit exploratory option,
  label them prominently, and retain selected-denominator/progress differences.
  Do not present these as the primary effectiveness result.
- Require every changed condition field to be declared. Allow declared joint
  treatments but label them as a combined intervention. Identical conditions can
  be compared as independent replication only through an explicit replication
  mode; no silent no-change treatment.
- Compare all shared protocol identities, including renderer, memory assertions,
  query policy, reader/evaluator settings and available provenance. Retain strict
  code compatibility. Module-specific differences are allowed only when implied
  by the declared architecture treatment, with the effective differences listed.
- Never silently intersect case cohorts or repeats. Keep operational failures
  distinct from semantic incorrectness: the primary result is confirmed success.

Add a multi-report campaign comparison with matched explicit repeat IDs, one
independent run per arm/repeat, and a fixed condition within each arm. Report
per-repeat deltas and their spread before an aggregate. Use paired history
clusters and paired repeat blocks under a documented resampling method; do not
treat repeated generations as new independent questions. State when history or
repeat variation cannot be estimated. Validate interval behavior on synthetic
clustered data before adopting the method; do not copy LoCoMo statistics without
checking the different experimental units.

Acceptance: reject active/self/undeclared/mismatched/reused inputs; accept stopped
completed operational failures without erasing them; missing judgments require
completion or explicit exploratory mode; fixed seeds reproduce interval output.

## 3. Source-bound fidelity and QA diagnosis

Extend offline review preparation/scoring through the report adapter. Resolve
LongMemEval's `longmemeval-dataset` artifacts, question IDs and occurrence-specific
message IDs without losing repeated session occurrences. Use the artifact-aware
loader for native saved runs. Preserve existing LoCoMo annotation compatibility.

Create a versioned review schema linking each label to report/build/event/attempt
identity, exact source/output/context hashes, verified source-message spans,
reviewer provenance and rationale. Reject stale, duplicate or mismatched labels.
Keep review data outside memory formation and reader inputs.

Support three distinct review tasks:

1. Source proposition survival: preserved/lost/distorted/misattributed/uncertain.
   Retain the existing preserved/lost/contradicted/uncertain contract for old
   reviews; define a versioned mapping rather than silently relabeling it.
2. Output-claim grounding: supported/unsupported/contradicted/uncertain, with a
   declared exhaustive or sampled claim-selection protocol and coverage. Source
   proposition recall alone must not be called a hallucination rate.
3. QA diagnosis: reviewed evidence sufficiency in the exact supplied context,
   reader failure, evaluation uncertainty and operational failure. Permit multiple
   contributing labels and uncertainty; do not infer causes from wrong QA alone.

For repeated-loss analysis, freeze a reviewed fact set and checkpoint-selection
rule before labeling. Assess eligible facts only after their introduction. Link
accepted outputs and selected complete retry candidates to their exact inputs;
retain incomplete outputs as diagnostics, not complete fidelity targets. Report
first observed loss/distortion and later recovery only within reviewed checkpoints.
Depth/outcome associations remain descriptive, not causal claims.

Acceptance: round-trip LoCoMo and LongMemEval fixtures; source/hash tampering and
annotation leakage checks; repeated-session identities; retry-to-candidate links;
human/external reviewer provenance and incomplete-review bounds.

## 4. Measurement boundaries and minimal new recording

Use existing provider timing/usage first. Report provider request durations
separately from application wall times. Keep all-attempt totals alongside
first-attempt measurements when attempt boundaries are actually available.

Version new query-attempt records with attempt ID, start/outcome/duration and
prediction linkage; preserve the existing cumulative query duration. Instrument
checkpoint/serialization wall time only where needed, with documented nesting so
overlapping timers are not added together. Archive persistence failures remain
fatal under the existing contract.

Label `peak_active_tokens` as committed-state peak. Derive largest observed
staged source from event records and full-request measurements only when the
relevant exact payload/count exists. Do not call conservative UTF-8 byte envelope
checks exact provider token counts or a process-memory peak.

Missing old fields remain null with coverage indicators. Pricing is deferred;
any later monetary estimate needs dated model/cache/reasoning rates and explicit
unknown-usage bounds.

Acceptance: retry/resume fixtures distinguish per-attempt from cumulative times;
old reports retain meaningful unavailable values; timing instrumentation does not
change budget decisions, prompts, rollback or request contents.

## 5. Controlled completed experiments — after offline checks

Prepare a frozen development manifest with all six task types and explicit
abstention coverage, source/dataset identities, conditions, repeat IDs, evaluator
policy, review subset and failure/coverage rules. Smoke selection is transport
validation only. Decide repeat count and cohort size from an explicit precision
target and pilot variation rather than promising an arbitrary reliable size.

Compare retention first with trigger/mode/reader fixed; compare mode separately
and report achieved footprints. Rebuild each arm independently from raw history.
Keep review/prompt development separate from the final evaluation cohort.

Preparation and offline analysis are in scope. New paid execution is a separate
explicit action, following review of the concrete frozen manifest and estimated
usage. No provider calls are part of this planning task.

## Deferred algorithm extension

Do not change the current prompt, 90% goal, 5% tolerance, retry limits or memory
algorithm as part of analysis work. After the first analysis deliverable, consider
named strategies implemented under one code version with versioned strategy and
prompt identities, while controlling reader/evaluator/dataset/tokenizer settings.
Do not weaken source compatibility to compare arbitrary historical code changes.

## Implementation order and validation

1. Report adapter, artifact-aware loading, offline condition table and specs.
2. Comparison safeguards and repeat-aware campaign comparison.
3. Browser analysis presentation/export using the same analysis contract.
4. Fidelity adapter, reviewed failure diagnosis and checkpoint/candidate reviews.
5. Minimal missing recording and measurement-boundary documentation.
6. Frozen experiment manifest; completed runs only when separately requested.

Use fake tokenizers/providers and small hand-calculated fixtures. Run targeted
LongMemEval, compaction-evaluation and comparison tests, then affected web/UI and
resume/recording regressions. New provenance fields may alter execution identity;
preserve old reports as readable and require new constructions where the strict
resume contract requires them. Do not silently rewrite existing manifests or
policy identities. Update both benchmark specifications with definitions,
denominators, compatibility and examples. Offline checks establish analysis
correctness, not live compressor fidelity or benchmark effectiveness.
