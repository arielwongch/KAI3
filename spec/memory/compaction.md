# Compaction memory

Implemented locally 2026-11-10. Research and future experiment methodology:
[proposal](../../plans/compaction_research_2026-11-10.md).

`compaction` replaces the complete active memory with an inspectable text summary
using the existing DeepSeek memory API. It is not OpenAI's native encrypted
compaction. It supports arbitrary retained percentages and one-time or repeated
operation. No adaptive controller or effectiveness result is included.

## Configuration

| Setting | Default | Meaning |
| --- | --- | --- |
| `retain_percent` | 50 | Finite number greater than 0 and at most 100; booleans rejected. |
| `compaction_mode` | `one_shot` (chat UI/terminal select `repeated`) | One-time before benchmark QA, or repeated during writes. One-shot chat is manual only. |
| `compaction_trigger_tokens` | 2000 | Repeated-mode active-memory threshold, independent of percentage. |
| `compaction_source_entries` | null | One-shot source: all entries, or the last N complete entries. Repeated mode rejects a finite source cap. |
| `memory_context_tokens` | 8000 | Reader allowance, independent of trigger and percentage. |

Factory callers may inject `tokenizer` and `compressor`. The latter has the same
`(system_prompt, input) -> (text, latency, total_tokens)` interface as `API.call_api`.
Shared factory `extractor`/`embedder` injection is ignored; there is no embedding
or retrieval component. `retrieval_k`, summary caps, and window-size controls do
not apply.

The versioned renderer joins entries with two newlines, without hidden labels.
Compaction counts use the pinned Hugging Face tokenizer for
`deepseek-ai/DeepSeek-V4.1-Flash-1017` at revision
`08c8657f02291e11b6f6b63e0e16014f8e748518` (the current `deepseek-flash` API
model), not the benchmark's MiniLM tokenizer. If the provider retargets the API
alias to a different model, update and verify the tokenizer pin before using it.
Let N be the complete rendered memory count under this provider tokenizer:

`target_tokens = floor(N * retain_percent / 100)`

The target is a goal with a fixed **10% relative overshoot tolerance**:
`acceptance_limit_tokens = min(N, floor(target_tokens * 1.10))`.
For a 4,788-token target the upper bound is 5,266 tokens. An output of
5,267 tokens requires a shorter retry. The replacement cannot grow beyond
the original memory. Actual retained percentage is
`100 * after_tokens / before_tokens`. This excludes the fixed system prompt and
new question. The same pinned provider tokenizer counts source, target, output,
reader context and write thresholds.
Benchmark reports record this effective tokenizer and revision at the top level.
Compaction analysis derives its tokenizer label from saved memory/event evidence,
so older reports with a MiniLM top-level label still show the measured tokenizer.
Missing or mixed identities produce a null single-tokenizer label; the
`tokenizers` list exposes the identities found. Resume preserves the tokenizer
recorded with each frozen memory. Histories may contain both legacy MiniLM and
provider attempts; new builds always use the provider tokenizer in both local
and detached execution. Mixed reports expose all identities in `tokenizers` and leave the
top-level `tokenizer` and `tokenizer_revision` null.
Only snapshots explicitly marked `formation_complete=true`, without errors,
are eligible for reuse; cancelled and partial legacy artifacts are rebuilt.
Rejected legacy restores preserve the current tokenizer and active state.
Compression totals and ratios are withheld when eligible events use different
tokenizer identities. `analysis.by_tokenizer` reports comparable groups separately.
100% preserves memory exactly and makes no compressor call. Empty memory is also
a no-op. An infeasible tiny target fails rather than silently raising the budget.

## Lifecycle

One-shot benchmark ingestion stores raw chronological turns, optionally keeping
only a declared latest-N window. It compacts once after ingestion and uses that
same state for all questions. No question, answer, category, or gold evidence is
given to the compressor. Separate percentage runs independently rebuild from raw
input; they do not compress each other's outputs.

Repeated mode checks a staged append. If adding a complete turn would exceed the
trigger, it compacts the existing state, then appends that turn. If the new turn
still will not fit, it may compact the combined staged state once under an
`oversized_append` event. That operation validates and retries against the smaller
of the tolerance-adjusted allowance and trigger, recording `acceptance_limit_tokens`
separately from the percentage's `target_tokens`. If no complete candidate fits,
the entire write rolls back. There is no unbounded fit loop. Subsequent compactions see only the
previous summary and newer raw turns, with no hidden raw-history retrieval.
Blank and explicitly incomplete entries do not advance ingestion. There is no
forced final partial-batch flush in repeated benchmarks.

The 100% repeated reference never frees space. It remains uncompressed and is
subject to the reader/provider guard; it is not silently converted to a sliding
window. Use matching source prefixes that fit, or a separate full-context arm.

The production prompt uses the tested `limit_recent_changes` policy. It keeps
outstanding commitments, current preferences and corrections, records the latest
supported state once, and drops resolved tasks and routine exchanges. The controller
starts at 90% of the smaller of the target and allowance. The prompt asks for half
that controller value, rounded down with a minimum of one token. For a 5,000-token
target it requests 2,250 tokens. After a complete oversized response of C tokens,
the controller tightens its value G to `max(1, min(G - 1, floor(G * G / C)))`.
The next prompt again requests half the controller value. The policy identifier is
`recent-changes-adaptive-goal-v8-3attempts-2pct-progress`.

Each operation permits at most **three total generation attempts**. After the
first complete oversized draft, a later complete oversized repair must reduce
the best prior complete draft by at least **2%** to justify another attempt.
Exactly 2% permits continuation. A fitting complete output is accepted before
this progress test, including a near miss repaired by less than 2%. Stagnant or
growing outputs stop with `stop_reason=insufficient_progress`. Empty/incomplete
responses never establish a draft or a progress comparison. They preserve the
current text goal and remain subject to the same three-attempt ceiling.

The API generation budget remains separate from accepted memory text: initial
`max_tokens=min(allowance + 8192, 16384)`. A `finish_reason=length` retry increases
this cap by 4,096, up to 16,384, if an attempt remains. A length-limited response
is rejected even when its partial text fits. Reasoning headroom never expands
the acceptance allowance. Limits are fixed in code with no user override.

The first generation uses the original source. After a complete but oversized
response, retries receive both the original source and the shortest complete
draft already returned. The original source is authoritative; the draft is an
editing aid. In repeated mode, "original" means this operation's active input
(possibly a previous summary plus newer turns), not recovered raw history.
Empty, non-text and incomplete outputs never become repair sources.
Retries apply the same priority policy when wording changes alone cannot meet
the goal. The configured percentage and acceptance allowance stay fixed.
If no complete draft exists, the next attempt uses the original source.
The nominal target, 10% tolerance and
configured retained percentage stay fixed; text is never sliced to manufacture a
passing result. Events record both the target and effective acceptance allowance,
as well as `tolerance_percent=10`, `reasoning_reserve_tokens=8192`, the versioned
retry policy and the actual measured size. Attempts additionally record the
next requested goal, previous best size and repair improvement where applicable.
Events record `min_progress_percent=2` and the stopping reason (`accepted`,
`insufficient_progress`, `attempt_limit`, or `non_budget_limit`). Event `max_output_tokens` records the
largest generation cap actually requested; each attempt records its own cap.
Reader and write
threshold safety checks remain in force.
Repair attempts also record `input_kind=draft_repair`, the exact candidate
artifact used, its measured tokens, the requested token count, the per-request
output cap, and the full request input. This preserves the original source
lineage and makes draft reuse auditable. Both original-source and repair inputs receive the provider-envelope
check. A newer oversized draft replaces the repair source only if it is smaller.
Including both source and draft increases request size and usage. If the combined
request exceeds the envelope, the operation fails and rolls back without another
provider call; neither input is silently truncated. Empty/incomplete responses
do not change the current memory-text goal or acceptance allowance.
Nonempty incomplete candidates retain their measured token count for diagnostics
but cannot be accepted. A failure to archive a returned candidate preserves known
usage and stops the benchmark as a durability failure rather than sending more
paid requests to later conversations.
Checkpoint callbacks are also fatal on persistence failure. Transaction-state
archiving is part of the commit boundary: a failure restores the original entries,
depth and counters, and no event is published as committed until all transaction
snapshots have been archived.
Exhaustion reports the rejection reason and final measured count, preserves the
committed state, and blocks QA for that conversation. Provider transport retries are separate
and remain in the shared request ledger. A conservative 1,000,000-token envelope
counts input UTF-8 bytes plus prompt/framing/output reserves before compression.

The 2026-11-16 bounded adaptive policy uses retry identifier
`priority-source-grounded-adaptive-goal-v7-3attempts-2pct-progress`. Events and snapshots
record the new base-prompt hash; archived requests contain the full dynamic
prompt, original source and selected draft. This is a new experimental policy,
not a compatibility migration: old-policy runs remain readable but cannot resume
under the new code. Start separate constructions for comparisons.
Offline tests validate budgeting, provenance, rollback and policy isolation;
they do not establish live formation success or semantic quality. Compare old
and new policies on identical conversations with repeated constructions, reporting
formation success, retained tokens, downstream QA, fidelity and all-attempt usage.
Include formation failures in end-to-end success, without assigning them a
semantic QA judgment. The strict campaign comparator currently requires identical
code and prompts, so it does not support this cross-policy comparison directly.

An explicitly authorized recovery for run
`50b659b0-bb2b-40ce-a6ed-8b2fd052f9d0` is available through
`python tools/recover_compaction_policy.py` (validation only) and `--apply`.
It checks the exact old/new execution hashes and unchanged reader/judge controls,
requires unanswered formation failures, preserves all cases, frozen memories,
original archives and costs, and backs up the original checkpoint beside its
artifact database before publication. `policy_migrations` records the original
report hash, old/new code and prompt identities, and pending samples. Only failed
formations are rebuilt on the next normal resume. The ordinary compatibility
guard is unchanged for prompt-policy mismatches; this tool is not a general
override. Migration history survives subsequent resumes, and the paired campaign
comparator rejects these mixed-policy recovery reports. The tool never launches
a worker or makes provider calls.

Failure or cancellation preserves committed active entries, counters, and depth;
attempt events and their costs remain recorded with `committed=false`. A lock
serializes retrieval, inspection, manual compaction, and writes. Chat's session
lock also serializes complete chat requests against manual compaction.

## Context and diagnostics

Compaction supplies the complete active state. It never uses the generic summary
fitter or silently drops a raw turn to satisfy the reader budget. Exceeding the
allowance fails with a message to raise the allowance or compact further. For a
pure percentage study, ensure the uncompressed reference and every replacement
fit the same reader allowance; the default 8,000 tokens may be insufficient for
a complete conversation. Use an explicit 40,000-token reader allowance for the
current bundled full-conversation percentage sweep including its 100% reference.

Inspection contains active entries, configuration, peak committed active tokens,
ingestion/omission counters, depth, and detached event records. Events record
source/output hashes, parent, source IDs, raw/compressed counts, target/actual
counts and percentages, reasons, byte sizes, attempts, response metadata, usage,
validation results, timing, and commit status. Source IDs are lineage only;
they do not prove the corresponding facts survived. Evidence recall is therefore
left unavailable for compacted summaries.

Events are not reader entries. Logical stored text counts active memory only;
serialized snapshot sizes include audit metadata. Exports additionally contain a
hashed frozen artifact, so export bytes are not equal to active-memory storage.
Missing usage remains unknown, including failed requests. Provider cache and
reasoning usage details are retained when returned. Existing analysis counts
formation plus answering and reports judging separately.

Benchmark resume reuses a successful frozen compaction artifact for unfinished
questions. Its source conversation hash, configuration, tokenizer, prompt,
renderer/policy, and model settings must agree. Original ingestion cost remains
in previous builds; reuse adds preparation time but no new compaction calls.
Invalid artifacts block ingestion instead of silently producing a new memory.
Failed original ingestion may be retried from the raw source as a new build.
The exact audited migrations from the original two-attempt compactor and first
three-attempt repair to the audited retry repair permit frozen-state reuse; exports retain previous code
identities and all original ingestion costs. Other execution-source changes still
require matching identities.

Compare Runs labels configurations and exposes requested percentage, mean actual
percentage per committed event, compaction time, and logical compaction attempts
on the scatter axes. Time/attempts include all recorded builds, not just current
snapshots, and retain whole-run scope under category filtering. Mean actual
percentage is not an estimate of information retained from the original history.

## Using the feature

Select Compaction in Chat or Test Benchmark. Chat settings lock after the first
request; **Compact current memory** has a separate editable percentage for a
manual operation. The diagnostics export includes manual-operation costs.

```powershell
python src/Benchmark.py --dataset data/locomo/locomo10.json --output instance/compaction-35.json --modules compaction --retain-percent 35 --compaction-mode one_shot --compaction-source-entries 50 --memory-context-tokens 8000
python src/TerminalInterface.py --memory-module compaction --retain-percent 35 --compaction-mode repeated --compaction-trigger-tokens 2000 --memory-context-tokens 2000
```

Both commands above make provider calls during use. Terminal compaction supports
`/compact 25` (or `/compact` for the configured percentage). Its `metrics` command
prints the detached memory snapshot and recorded operations; compaction mode also
prints its accounting with each operation.

Prepare a sweep without provider calls, using a new output directory:

```powershell
python tools/compaction_sweep.py --dataset data/locomo/locomo10.json --output-dir instance/compaction-study --percentages 100 75 50 35 25 15 10 5 --reader-tokens 8000 --source-entries 50
```

The helper freezes the dataset and source hashes and writes independent
conditions to `campaign.json`. `--repeats N` creates repeated builds. Add
`--execute` when intentionally creating a new paid campaign. Existing output
directories are rejected to preserve prior experiments. It does not select an
optimal ratio, calibrate a judge, or train an adaptive policy.

Implementation: [Compaction.py](../../src/Compaction.py). Offline coverage:
[test_compaction.py](../../tests/test_compaction.py), frontend state tests, and
comparison UI tests. Real-provider fidelity, quality/cost curves, and optimal or
adaptive settings require the separately planned matched experiments.

## First-attempt prompt trial

The [prompt trial](../../tools/compaction_prompt_trial.py) runs the current
production prompt and 20 research candidates on matched LoCoMo inputs. Each
candidate receives the same source, model settings and API generation cap.
The 85% and 80% candidates intentionally change the working token goal from
4,500 to 4,250 and 4,000 for a 5,000-token target. The application tokenizer
measures the exact returned text after stripping surrounding whitespace.

```powershell
# Read all 21 rendered system prompts.
python tools/compaction_prompt_trial.py --variants all --show-prompts
# Preview the experiment and call count.
python tools/compaction_prompt_trial.py --variants all --target 5000
# Run one matched screening sample. This sends the sample to DeepSeek and incurs API charges.
python tools/compaction_prompt_trial.py --variants all --samples conv-43 --execute --output instance/prompt-screen.jsonl
```

If a provider call fails, reuse the same options and output path with
`--resume`. Omit `--execute` to check the saved and pending counts without
making provider calls.

```powershell
python tools/compaction_prompt_trial.py --variants all --samples conv-43 --resume --output instance/prompt-screen.jsonl
python tools/compaction_prompt_trial.py --variants all --samples conv-43 --resume --execute --output instance/prompt-screen.jsonl
```

Without `--samples`, the runner uses the shortest and longest eligible LoCoMo
sources, for 42 logical calls with `--variants all` and one repeat. Run
finalists and the baseline on fresh sample IDs with `--repeats` and a new
output path. Compare complete responses at or below 5,000 using
`within_target`. The report also tracks the current 5,500-token allowance,
latency, usage, and the exact prompt and response for each call. For candidates
that consistently fit, check the same source-verified claims across outputs
for retention, attribution, corrections, uncertainty and contradictory claims.
The trial measures first attempts. Validate the finalists in the compactor's
normal retry and QA flow before adopting one.

Use `--retain-percentages` to compare the same prompts at multiple fractions
of each source. The trial floors each source's token count times the chosen
percentage. This preview covers four prompts at three percentages on one
conversation, for 12 logical calls.

```powershell
python tools/compaction_prompt_trial.py --samples conv-43 --variants baseline section_checkpoints goal_80_percent weighted_sections --retain-percentages 5 10 20
```

Add `--execute --output instance/prompt-retention.jsonl` to run the sweep.
The report groups `within_target` and `within_current_allowance` by percentage.

Use the LongMemEval renderer to compare the same prompts on one question's
history. The trial sends the timestamped history during execution and leaves
the future question, reference answer, and evidence labels out of the request.

```powershell
python tools/compaction_prompt_trial.py --dataset-kind longmemeval --samples 4f54b7c9 --variants baseline section_checkpoints goal_80_percent weighted_sections --retain-percentages 75 25 50
```

LongMemEval histories can make all three targets exceed the 16,384-token
generation cap. The API cap includes reasoning. In that case `within_target`
can distinguish incomplete responses, but successful responses will all be
shorter than the requested ceilings. Compare actual output lengths to see how
much of the source each prompt retained.

For repeated compaction, use the [repeated trial](../../tools/compaction_repeated_trial.py).
It feeds the full history to the production repeated writer using the
LongMemEval 10,000-token trigger. Each prompt starts with fresh memory at
75%, then 50%, then 25%. The repeated trial accepts complete outputs up to
10% above each target, subject to the source size and any tighter trigger limit.
Failed compaction stops that prompt's remaining conditions. The next prompt
then starts at 75%. Comparisons cover memory formation.

```powershell
python tools/compaction_repeated_trial.py
python tools/compaction_repeated_trial.py --execute --output instance/prompt-repeated.jsonl
```

The first command previews the plan. The second sends source history to
DeepSeek as needed and incurs charges. Each percentage may make multiple
provider calls as the history is ingested. Add `--resume` with the same
options to reuse saved conditions. If interrupted during a condition, resume
restarts that condition from empty memory.

The limit-first screen uses the same 10% tolerance with four prompts designed
to leave working headroom or drop whole notes as memory grows. An eligible
prompt must ingest the full history within the measured allowance at 75%, 50%,
and 25%. Measure answer accuracy after a prompt passes that gate.

```powershell
python tools/compaction_repeated_trial.py --variants limit_rebuild_55 limit_rebuild_35 limit_note_quota limit_replace_notes
python tools/compaction_repeated_trial.py --variants limit_rebuild_55 limit_rebuild_35 limit_note_quota limit_replace_notes --execute --output instance/prompt-limit-first.jsonl
```

The section budgets and private planning adapt published plan-and-write
strategies. The checkpoint prompt uses private section-level estimates, inspired
by research on explicit countdowns that counted English words or Chinese
characters. Those studies do not establish 5,000-token DeepSeek performance.
[Plan-and-write](https://www.amazon.science/publications/plan-and-write-structure-guided-length-control-for-llms-without-model-retraining)
[Countdown-aided prompting](https://arxiv.org/abs/2508.13805)

The densification prompt adapts the idea of adding specific facts while holding
length steady. Atomic claims and selective source IDs support finer-grained
review of faithfulness. The prompt trial leaves the production implementation
and its retry policy alone.
[Chain of Density](https://arxiv.org/abs/2309.04269)
[LongEval](https://aclanthology.org/2023.eacl-main.121/)
[Dialogue summarization faithfulness](https://aclanthology.org/2022.emnlp-main.325/)
