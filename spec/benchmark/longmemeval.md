# LongMemEval memory-module comparison

Implemented 2026-11-15. This is a separate benchmark protocol using KAI3's existing
memory modules, provider transport, exact request archives, frozen memory state,
and atomic report writer. LoCoMo's browser runner and old reports are unchanged.
LongMemEval reports are **not inputs to the LoCoMo Compare Runs page**; use the
paired comparison command below. No benchmark effectiveness claim follows from
the offline tests.

## Local website

Start the existing Flask server with `venv/Scripts/python.exe src/app.py` and open
`http://127.0.0.1:5000/longmemeval`, or select **LongMemEval** in the home page or
sidebar. Restart an already-running server after updating its source.

The interface shares LoCoMo's benchmark setup sections, architecture cards,
sidebar saved-run navigation, progress screen and report components. **New
benchmark** opens a fresh setup; selecting a saved run restores its progress or
report. Polling does not interrupt configuring a new run. During execution,
**View partial results** opens the live report, and completed runs open it
automatically.

Saved runs use the same compact condition/settings summary and expandable
**Run configuration** as LoCoMo. Expanding settings survives status refreshes.
The configuration records effective defaults and selected IDs once preparation
finishes. **Export** downloads a self-contained report JSON, including its audit
artifacts; **Export answers** remains the separate official-evaluation JSONL.
**Resume** appears only for unfinished work. **Delete** requires confirmation and
is disabled while the worker or a report download is active. It removes only
the selected run's owned files, preserving original datasets and independent
exports. LongMemEval exports retain their separate schema and do not enter the
LoCoMo comparison page.

The page detects S, M and Oracle files in `data/longmemeval`. Select a dataset,
question scope, memory architecture and scoring mode, then choose **Run benchmark**.
The browser defaults to the fixed 50-question S development baseline. The CLI
still selects all questions unless `--question-ids` is supplied. The optional smoke selection
freezes the first question of each available task type. The page exposes compaction, sliding window, full context and question only;
the CLI supports the remaining architectures. Starting or resuming makes paid
provider calls using the same `src/.env` credentials as chat.

Website runs use a hidden independent Python worker and survive closing the page
or web server. Keep the computer awake. Saved runs show progress, per-question
answers, failures, judged accuracy and evaluation coverage. **Cancel run** requests
cooperative cancellation; an in-flight provider call may finish first. **Resume
unfinished work** reuses saved predictions and completed memory, subject to the CLI's source
and configuration compatibility checks. Incomplete memory builds restart.

Web-created runs live in `instance/longmemeval` with `.web.json` settings,
`.status.json` browser summaries, a report JSON, SQLite artifacts and a worker log.
The browser lists web-created runs; existing CLI runs remain accessible by CLI.
Export answers from the page for official scoring. The adapted DeepSeek judge is
clearly labeled and is not the official evaluator. No paid run is started by
opening the page or polling saved status.

## Data and experimental controls

Download `longmemeval_s_cleaned.json` from the
[official cleaned dataset](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned).
Use the exact dataset commit as `--dataset-revision`. The runner also hashes the
original file and parsed dataset. It does not download data or contact providers
when preparing a report. Start with S; run Oracle and M as separate variants.

Every selected question has its own fresh memory. Sessions retain dataset order;
each complete user or assistant message is ingested separately. Roles, dates,
session IDs and stable message IDs appear in both text and metadata. The final
question/date, answer, `has_answer`, and evidence-session labels are never written
to memory. The final question/date go to the reader only after formation;
reference labels go only to evaluation. Queries never write their answers back.
The renderer intentionally does not reuse LoCoMo's named-participant assertions.
Official numeric reference answers and empty message strings are preserved.
Repeated session IDs remain in dataset order; message identities include the
session's array index so repeated occurrences do not collide. Evidence labels
continue to use the original session IDs. The v2 renderer records this policy.

All modules use the same pinned provider tokenizer for their reader context
budget. Its offsets support existing summary packing. Module-specific limits
remain explicit controls. Compaction supplies the complete active state and
raises if it cannot fit. Other modules use their existing context packing,
including summary shortening where already implemented. Full context is an
explicit unpacked baseline subject to the full-request guard; question-only has
no history. These baseline conditions are not equal-storage experiments.

Supported module names are the existing KAI3 module names, plus `full_context`
and `question_only`. `no_memory` retains the existing full-context alias. The
condition validator reuses the existing module-control validator only; history
ingestion, question categories and judging are LongMemEval-specific.

Choose and freeze development question IDs in a JSON array. With no
`--question-ids`, all instances in the file are selected. Do not tune compaction
prompts on the final evaluation subset. Run each configuration independently
from the original dataset and use matching repeat IDs for comparisons.

## Prepare and execute

Run from the repository root using the project's Python environment. A condition
file `data/longmemeval/sliding.json` can contain:

```json
{
  "module": "sliding_window",
  "max_stored_entries": 100,
  "memory_context_tokens": 10000
}
```

Prepare without model/tokenizer loading or provider calls:

```powershell
python tools/longmemeval.py run --dataset data/longmemeval/longmemeval_s_cleaned.json --variant s_cleaned --dataset-revision EXACT_DATASET_COMMIT --condition data/longmemeval/sliding.json --output instance/longmemeval/sliding-r1.json
```

Inspect the report manifest, then explicitly enable paid requests. This example
saves answers for official evaluation instead of invoking the adapted judge:

```powershell
python tools/longmemeval.py run --dataset data/longmemeval/longmemeval_s_cleaned.json --variant s_cleaned --dataset-revision EXACT_DATASET_COMMIT --condition data/longmemeval/sliding.json --output instance/longmemeval/sliding-r1.json --resume --execute --skip-judge
```

For compaction, use a separate condition file and report:

```json
{
  "module": "compaction",
  "retain_percent": 50,
  "compaction_mode": "repeated",
  "compaction_trigger_tokens": 10000,
  "memory_context_tokens": 10000
}
```

`--repeat 2` identifies another independent construction; it does not reuse the
first repeat. Resume requires matching dataset, selection, condition, repeat,
source identities, prompt identities and tokenizer. Existing outputs are never
overwritten without `--resume`. Changes to execution sources require a new run.

## Logging and recovery

Reports use `schema=kai3-longmemeval-v1`. They contain:

- A manifest with hashes, source identity, selected IDs, condition, repeat and
  scoring policy.
- An archived original dataset, used for reconstruction and evaluation only.
- Per-instance build attempts, message cursors, session-boundary storage metrics,
  final inspection and frozen logical memory (including vectors where present).
- Exact provider requests/responses through the existing recorder, including
  failed requests, retries and token usage. Compaction archives include candidate
  outputs and acceptance/rejection details.
- Supplied reader context, exact messages including the question date, prediction
  artifact and optional judgment.
- Selected-denominator summaries and separate failures for ingestion, answering,
  full-request overflow and judging.

Provider calls checkpoint before sending and after responses. Formation also
checkpoints at session boundaries and completion. Completed formation is reused
after an answer failure. A saved prediction is reused after a judge failure.
**Incomplete formation restarts from the first message**; prior attempts and
their costs remain in the report. The cursor is diagnostic, not permission to
resume a partial logical memory that was not frozen. This avoids duplicated or
missing ingestion. A process crash can leave unknown usage/runtime; it must not
be described as zero cost. Large inline archives can make checkpointing costly.

The CLI reuses KAI3's SQLite artifact store: immutable payloads are saved once,
then the small report index is atomically replaced. Keep the JSON report and its
`RUN_ID.artifacts.sqlite3` file in the same folder when copying a run. Use
`BenchmarkStore.read_json` to load reports with their artifacts; bare `json.load`
reads only the on-disk index. This avoids rewriting all source histories at each
checkpoint. The in-memory source and archive can still be large, especially on M.

The common tokenizer load is separately timed. Construction/query times include
recording overhead. Query timing excludes judging. Requested and returned model
identities remain recorded by the provider transport; immutable remote model
reproducibility is not guaranteed. Tokens are reported separately for memory,
answering and judging; unknown usage stays null. No monetary savings are claimed:
there is no historical/cache-aware price table in this protocol yet.

## Scoring

Without `--skip-judge`, KAI3 uses DeepSeek with a **versioned adaptation** of the
LongMemEval task rubrics, not the official evaluator. This is labelled in the
manifest and each judgment. It preserves distinct update, temporal, preference
and abstention rules. Invalid/incomplete judge output is a judge failure, not an
incorrect answer. Calibrate this judge before interpreting its absolute scores.

For reference evaluation, export predictions:

```powershell
python tools/longmemeval.py export --report instance/longmemeval/sliding-r1.json --output instance/longmemeval/sliding-r1.predictions.jsonl
```

Run a pinned checkout of the
[official evaluator](https://github.com/xiaowu0162/LongMemEval/blob/main/src/evaluation/evaluate_qa.py).
Its script accepts `gpt-4o PREDICTIONS_JSONL REFERENCE_JSON` and currently resolves
that judge name to `gpt-4o-2024-08-06`. Follow its environment instructions and
record the evaluator commit independently. The official script writes
`PREDICTIONS_JSONL.eval-results-gpt-4o`.

Import those labels into a new report:

```powershell
python tools/longmemeval.py import-labels --report instance/longmemeval/sliding-r1.json --labels instance/longmemeval/sliding-r1.predictions.jsonl.eval-results-gpt-4o --evaluator-model gpt-4o-2024-08-06 --evaluator-revision EXACT_EVALUATOR_COMMIT --output instance/longmemeval/sliding-r1.official.json
```

Imports require every exported prediction exactly once, identical answer text,
matching judge identity and boolean labels. Missing/unknown/duplicate labels are
rejected. Ingestion/answer failures without predictions remain in the report.
The raw imported labels are archived; existing adapted judgments are retained as
previous judgments. Official evaluation expense is not inferred from labels.

## Metrics and comparisons

- Judged accuracy = correct / valid judgments.
- Evaluation coverage = valid judgments / selected instances.
- Confirmed end-to-end success = correct / selected instances. Unscored cases
  are unconfirmed successes, not automatically semantically incorrect answers.
- Accuracy is broken down by the six original question types. Task-average is
  reported only if all six types have judgments; coverage must be read alongside
  it. Abstention is an overlapping slice detected with the official `_abs` marker.
- Post-packing evidence-session access counts only intact original messages.
  At least one message from a relevant session is weaker than evidence-turn or
  fact recall. Summary source IDs are ancestry, never proof of retained facts.
  Semantic summary fidelity remains unavailable without external annotation.
- Construction attempts and query latency report counts, totals and p50/p95.
  Monetary cost is unavailable until explicit pricing is supplied.

Compare two scored conditions within the same repeat:

```powershell
python tools/longmemeval.py compare --left instance/longmemeval/sliding-r1.official.json --right instance/longmemeval/compaction-r1.official.json --output instance/longmemeval/paired-r1.json
```

The command checks matching source, selected IDs, reader budgets, tokenizer,
answer protocol and evaluator. It computes right minus left confirmed-success
percentage points with a paired history-cluster bootstrap. Shared exact histories
stay together. With one independent cluster no interval is reported. The command
does not pool repeats; analyze repeat-specific comparisons and retain run-level
uncertainty rather than treating repeated runs as new independent questions.

## Offline verification

```powershell
python -B -m unittest discover -s tests -p test_longmemeval.py -v
```

Tests use fake tokenizers/providers. Passing tests establishes protocol and audit
contracts, not LongMemEval accuracy or provider length compliance. No public data,
paid provider execution, human calibration or full benchmark score is bundled.

## Minimal compaction analysis update (2026-11-16)

Saved summaries now include `summary.compaction` for compaction conditions
(`null` for other modules). It summarizes all recorded builds, including failures
and interrupted attempts: deduplicated events, status/commit counts, generation
attempts, rejection reasons, retry recovery, build outcomes, and completed-build
active tokens/depth. Conflicting event copies are excluded and counted; missing
identities are counted. Events duplicated in build diagnostics and final memory
are counted once within that construction.

Retry recovery counts operations accepted after a rejected generation divided by
operations with a rejected generation. Accepted-but-rolled-back operations are
reported separately from accepted-and-committed operations. Transport failures
without a validation rejection do not enter this denominator. No-op events remain
separate from generation attempts. Event retention values are grouped by tokenizer
and include only committed completed operations with measured counts. They measure
output divided by immediate input, not original-history footprint or fact survival.
The original-history footprint ratio remains explicitly unavailable; this summary
never loads a tokenizer, resolves artifacts or makes provider calls. Status polling
continues to read the saved summary.

Comparison now requires distinct completed runs, independent recorded construction
IDs, settled case outcomes, and a judgment for every saved prediction. Completed
operational failures remain in the selected denominator. Active/stopped partial
runs and pending judge work are rejected. Declared-treatment validation,
repeat aggregation and semantic fidelity integration remain future work.

These Python source changes alter execution identity. Existing reports remain
readable/exportable; strict resume and cross-source comparison checks still apply.

## Reader reasoning effort

LongMemEval reader requests use `reasoning_effort=low` with thinking enabled.
The saved manifest records the same setting. All LongMemEval DeepSeek requests explicitly use low reasoning effort, including
memory formation, compaction and judging. Memory/reader thinking stays enabled;
the adapted judge keeps thinking disabled. Its effort setting is supplied for
consistent request provenance and has no active reasoning while thinking is off.
The memory override is scoped to the run and reset on success, failure or
cancellation; chat and LoCoMo retain their existing defaults.
Runs prepared under the earlier high-effort reader cannot resume under this
configuration because reader settings and execution identities must match.

## Fixed 100-question development baseline

Use `data/longmemeval/baseline100-ids.json` for every baseline condition. Its
companion `baseline100-manifest.json` freezes the dataset hashes, revision,
selection rules and IDs. There are 17 questions each for user, assistant,
multi-session and temporal reasoning, and 16 each for preference and knowledge
update. Twelve questions are abstentions, three from each type that contains
abstention cases in this dataset. Selection spans history-character-length ranks
within each type/abstention group, without using answers or model outcomes.
Character length is a selection proxy, not a token count. This balanced subset is
a development cohort; its aggregate score does not estimate the original
500-question distribution. Keep a separate final evaluation cohort.

The browser's **Fixed baseline** option uses the pinned S revision, saves the
actual selected IDs, and verifies the dataset-file hash before execution. Existing
saved runs keep their original selections. No run is started by selecting it.

For CLI preparation, add this argument to the documented `run` command:

```powershell
--question-ids data/longmemeval/baseline100-ids.json
```

To reproduce the files into a new directory without provider/tokenizer calls:

```powershell
python tools/prepare_longmemeval_baseline.py --dataset data/longmemeval/longmemeval_s_cleaned.json --dataset-revision 98d7416c24c778c2fee6e6f3006e7a073259d48f --output-dir instance/baseline100-reproduced
```

## Reduced baseline and diagnostic pilot (2026-11-16)

The default **Fixed baseline - 50** uses `baseline50-ids.json` and its manifest.
It is a subset of the frozen 100: 9 user, 9 assistant, and 8 each preference,
multi-session, temporal and update questions. Eight are abstention cases. It
retains the six question IDs attempted in the stopped run; this is an explicitly
development-oriented choice informed by observed failures, not an untouched
final evaluation cohort. Failed results and partial memory are not imported.

**Diagnostic pilot - same first 5** uses `pilot5-ids.json` and its manifest. These
are the same first five questions that exhausted ingestion retries. All five are
single-session-user questions, so this pilot can test formation reliability but
cannot measure performance across question types. New runs build fresh memory.
The old 100-question selection remains available; existing saved runs are unchanged.

For CLI use, pass `--question-ids data/longmemeval/baseline50-ids.json` or
`--question-ids data/longmemeval/pilot5-ids.json`. Selection does not start requests.
Reproduce the 50-question files into a new directory with:

```powershell
python tools/prepare_longmemeval_baseline.py --dataset data/longmemeval/longmemeval_s_cleaned.json --dataset-revision 98d7416c24c778c2fee6e6f3006e7a073259d48f --size 50 --candidate-ids data/longmemeval/baseline100-ids.json --include-ids data/longmemeval/baseline50-required-ids.json --output-dir instance/baseline50-reproduced
```

## Bounded adaptive compaction retries (2026-11-16)

New compaction runs use the v7 source-grounded adaptive-goal policy: three
maximum generation attempts and a 2% minimum size reduction for oversized repair
outputs. A fitting complete output is always accepted before checking progress.
The retained-percentage target and 5% relative tolerance are unchanged. Saved
summaries expose `compaction.stop_reason_counts`; exact requests, candidate
outputs, per-attempt goals, progress measurements and paid usage remain archived.
This policy affects the shared compaction module in chat and LoCoMo as well as
LongMemEval; their reader and reasoning settings are unchanged. Old-policy runs
remain readable, but use fresh constructions for the new policy. Neither the
stopped run nor its failed memory states are migrated. Offline tests establish
control behavior only; no paid pilot has been launched or success rate claimed.
