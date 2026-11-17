# KAI3

## Workflow reliability update — 2026-11-12

Chat now returns direct answers and preserves a completed answer if its memory
update fails. Use **Retry memory update** to retry storage without generating
another answer; finish that update before continuing the conversation. Invalid
summary responses preserve existing memory. Uncertain chat requests retain an
ID so reconnecting can recover the reply without duplicating the turn within
the same server session.

Benchmark cancellation remains separate from ingestion failure, empty question
selections are rejected, and storage metrics include nested memory tiers.
Provider outcomes remain distinct from local checkpoint errors. **Refresh** in
Compare Runs reloads selected reports even when their filenames are unchanged.
Terminal `--help` and imports no longer require credentials or start a chat.

The full offline suite passed **376 tests**, including the frontend wrappers;
JavaScript syntax and patch whitespace checks passed. See the
[workflow audit and implementation record](plans/workflow_dfs_audit_2026-11-12.md).
Restart the application to load changed code. Existing reports remain readable;
strict execution-source checks can require a new run for reports created before
these algorithm changes. No compatibility bypass or new model-quality claim is
introduced by this update.

## Documentation

LongMemEval is available at `/longmemeval` in the local website and through
`tools/longmemeval.py` for comparing the existing
memory modules on timestamped user-assistant histories. It includes isolated
ingestion, a common reader-budget tokenizer, archived requests and frozen states,
resume, official prediction export/label import, and paired comparisons. Run
`python tools/longmemeval.py --help`; preparation makes no provider calls.
See the [LongMemEval guide](spec/benchmark/longmemeval.md) for execution and scoring.
This CLI uses its own report schema; the LoCoMo comparison page does not read it.

[Component and feature specifications](spec/README.md) describe current memory,
benchmark, and frontend behavior. [Development plans and history](plans/README.md)
record phase status, dates, remaining acceptance work, and future proposals.
[Updates](UPDATES.md) summarize the latest committed changes and verification;
[project progress](PROGRESS.md) records dated evidence and limitations. The
[documentation review](plans/documentation_review.md) lists the files checked.
The workspace/result-library update was pushed to `main` as `8035e9b` on
2026-11-02. Documentation follow-ups do not imply a new release or deployment.

## Local setup

Install Python 3.12 first, then run the commands below from the project folder.
Choose the instructions for your operating system and terminal. Run each command
in order and stop if it fails; continuing can install packages into a different
Python environment. PowerShell users must use the Windows block below.

### macOS / Linux (Bash or Zsh)

```bash
cp src/.env.example src/.env
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python src/app.py
```

### Windows (PowerShell)

First check that the Windows Python launcher can find Python 3.12:

```powershell
py -0p
py -3.12 --version
```

The version check must report Python 3.12.x. If it fails, install Python 3.12
with the Windows launcher and reopen your terminal before continuing. With
Windows Package Manager available, install it using:

```powershell
winget install --id Python.Python.3.12 --exact --source winget --scope user
```

Then repeat `py -3.12 --version` successfully before running setup.

```powershell
if (-not (Test-Path -LiteralPath src/.env)) { Copy-Item src/.env.example src/.env }
py -3.12 -m venv venv
.\venv\Scripts\python.exe -X utf8 -c "import sys; print(sys.version); print(sys.executable); print('Virtual environment:', sys.prefix != sys.base_prefix)"
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe src/app.py
```

The Windows commands use the virtual environment's Python directly, so activation
and PowerShell execution-policy changes are unnecessary. If `py -3.12` cannot
find Python, install Python 3.12 and reopen your terminal. The environment check
must print Python 3.12.x, a path ending in `venv\Scripts\python.exe`, and
`Virtual environment: True`. `python3.12` and `source venv/bin/activate` belong
to the macOS/Linux instructions; `source` is not a PowerShell command.
The check uses UTF-8 so non-ASCII workspace paths can be printed on Windows.

Edit `src/.env` and replace `YOUR_API_KEY` with your DeepSeek API key before using
the chat. Copy the example file only during initial setup; copying it again
overwrites your saved configuration.

The server binds to loopback (`127.0.0.1`) by default. Set `HOST` explicitly if a different bind address is needed. Only the workspace/comparison stylesheets and scripts, and favicon, are served as public files.

Open http://localhost:5000 after starting the app. The home page links to Chat,
Test Benchmark, and Compare Runs. Press **Ctrl+C** to stop it.
On subsequent runs, macOS/Linux users activate the environment and run
`python src/app.py`; Windows users run `.\venv\Scripts\python.exe src/app.py`.
Install dependencies again when `requirements.txt` changes.

If port 5000 is occupied (for example by macOS Control Center/AirPlay), choose
another port:

macOS / Linux, with the virtual environment activated:

```bash
PORT=5001 python src/app.py
```

Windows PowerShell:

```powershell
$env:PORT = "5001"
.\venv\Scripts\python.exe src/app.py
```

Then open http://localhost:5001. The default remains port 5000.

### Startup messages and saved-run recovery

Pages start without loading provider clients, scoring libraries, or full saved
reports. The first chat initializes its provider client; the first scoring call
loads NLTK. Model/tokenizer loading still happens on first use of the relevant
memory mode. These first operations can take longer than subsequent requests.

Saved-run history uses small `.summary.json` cache files beside its snapshots.
Older reports are indexed when the history panel opens, with loading feedback
while larger reports are processed in the background. Full reports load when
opened or exported. Cache files can be rebuilt from the original snapshots;
they are excluded from the run list and removed when deleting their run.

To measure startup without opening a port or making provider requests:

```powershell
.\venv\Scripts\python.exe tools/profile_startup.py --repeat 3
.\venv\Scripts\python.exe tools/profile_startup.py --empty-store --repeat 3
```

`Requirement already satisfied` and pip update notices are informational. Flask's
development-server warning is expected when running this app locally.

A `Skipping unreadable benchmark snapshot` warning during history loading means
one saved run could not be restored. Other valid runs still load, and the unreadable file is left
unchanged. Inspect the named file in `instance/benchmark_runs/`, restore a valid
JSON backup, or move it into a recovery subdirectory to exclude it from loading.
Git conflict markers such as `<<<<<<< HEAD` make a file invalid JSON; preserve
both versions before resolving the conflict. Legacy reports remain viewable but
cannot resume under the current benchmark protocol.

`instance/` contains local runtime data and is excluded from Git. Keep exported
reports intended for sharing under `data/result/` instead.

## Compare saved benchmark runs

From a benchmark report, choose **Export to Compare Runs**, edit the JSON
filename, and save. The export fills in calculable missing metrics and offers
**Open Compare Runs** when saved. It works for saved runs and imported reports;
duplicate names offer Skip, Keep both, or Replace.

Open **Compare Runs** from the home page or visit `/compare`. It uses the same
sidebar and workspace layout as Chat and Test Benchmark, with collapsible desktop
navigation and a mobile drawer. Select existing results from `data/result/`, or
upload multiple benchmark JSON exports. Uploads
are enriched and saved directly in `data/result/` with their original filenames.
Duplicate names prompt separately for **Skip**, **Keep both** with `(1)`, `(2)`,
etc., or **Replace** a chosen existing copy. Uploaded and existing results share
the same **Rename** and **Delete** controls. Use **Download selected** for downloads.
The library sorts by
filename on load and refresh; older nested uploads remain usable.

Use **Save computed metrics** to persist enrichment. **Download selected** saves
each selected result as a separate JSON file; allow multiple downloads if your
browser asks. Rename keeps the file in its current library folder and rejects
name collisions. Delete asks for confirmation. All result operations are limited
to JSON files inside `data/result/`; traversal, absolute paths, symlinks, and
Windows junctions are rejected. Uploads use the app's 32 MiB request limit.

Missing answer, judge, and memory token totals are filled when prompt and
completion counts are available. Missing stored text bytes and entry counts are
derived from memory snapshots. Existing source fields are preserved. A versioned
`comparison` object records derived metrics, definitions, and added fields.
No API calls are made during analysis; missing correctness labels remain unknown.

Charts compare judged accuracy (fixed 0–100%), mean answer + judge tokens per
question, mean question runtime in seconds, and total stored text in KiB.
Non-percentage axes start at zero with configurable headroom. Filter by question
type, or use the question-type accuracy table to compare all types at once.
A single full-width scatter plot has independent **X axis** and **Y axis**
selectors for accuracy, tokens, storage, or runtime. Defaults are **x = mean
answer + judge tokens per question** and **y = judged accuracy**. Each run is a
point, with consistent colors and tooltips across axis changes. Chart typography
matches the surrounding UI at desktop and phone widths. The accuracy table keeps
its independent single-field sorting; unavailable table values stay last.
Coverage counts expose partial data. Storage remains run-level under filters.
Runtime includes each question's share of its conversation's memory formation
time plus retrieval and answering, excluding judging. The runtime breakdown
shows total formation time and each per-question component; allocation stays
fixed when filtering question types. Recorded rebuilds count once by ingestion
ID. Token means still exclude ingestion. Missing timings stay unavailable;
legacy exports may omit earlier query attempts. Match questions, models, and
protocols before interpreting differences between runs.

See the [Compare Runs specification](spec/frontend/compare_runs.md) for the JSON
contract, formulas, API endpoints, and coverage limitations. The benchmark's
read-only import view remains available separately at `/benchmark`.

## Agent memory modes

Create one memory module per conversation and pass it to the ReAct agent:

```python
from MemoryFactory import MemoryFactory
from ReAct import run_ReAct

memory = MemoryFactory.create_memory_module("sliding_window", max_items=10)
result, latency, tokens = run_ReAct(
	"Remember that the deployment is on Friday.",
	memory_module=memory,
)
```

For a rolling summary instead:

```python
memory = MemoryFactory.create_memory_module(
	"summarization",
	summary_limit=10_000,
)
```

The agent retrieves context before each run and stores the completed
user/assistant interaction afterward.

For semantic retrieval of past interactions or current user-stated facts:

```python
memory = MemoryFactory.create_memory_module("vector_store")
memory = MemoryFactory.create_memory_module("fact_store")
```

All fifteen modes are available in the chat UI, including **No memory** for a
baseline that stores and retrieves nothing. Each chat keeps its selected mode
and isolated memory for the lifetime of the server process. Restarting the server
clears memory; browser history does not restore it.

The semantic modes use `sentence-transformers/all-MiniLM-L6-v2` on CPU for
English-first retrieval. First use downloads the model into the Hugging Face
cache; subsequent runs reuse cached weights. The model is loaded lazily and shared
across chats. Vector memory indexes overlapping chunks but returns whole original
interactions. Fact memory uses the existing DeepSeek credentials to extract and
update current user-stated facts, then searches them using the same embeddings.
No external database server is required for these retrieval stores. Both stores default to unlimited capacity; callers can
configure finite capacity with oldest-record eviction.

### Periodic window modes

Select **Compaction** for a configurable retained percentage of the complete
active memory, counted with the pinned DeepSeek-V4.1-Flash tokenizer and sent
with a matching per-request output-token cap, either once before benchmark QA or
repeatedly at a separate token threshold. Chat also supports manual compaction. Requested/actual percentages,
attempts, latency, and usage are recorded, and successful frozen states are reused
on resume. See the [compaction specification](spec/memory/compaction.md) for CLI
examples, reader-budget rules, and the sweep preparation tool. No optimal or
adaptive percentage has been established.

Compaction starts with a 90% text goal, then tightens oversized repairs using
measured output size. It allows at most three generations and stops oversized
repairs that reduce the best prior draft by less than 2%. Repair requests include
the original compaction input and the shortest complete draft, and may omit lower-priority details to fit. The 5% acceptance
tolerance, bounded retries and rollback remain in force. This is a new prompt/retry
policy: start a new run instead of resuming an older-policy experiment. Offline
tests verify the mechanism; live formation success and QA trade-offs remain to be
measured.

Select **Windowed Summary** or **Windowed Fact Store** to retain the latest k
entries and update long-term memory every k entries, using one shared window
setting. Defaults are 10 user/assistant exchanges in chat and 100 speaker messages
in benchmarks. Benchmarks flush a final partial batch before answering; session
boundaries do not reset the counter. Fact updates can add, replace, or remove
multiple facts per extraction. See the [periodic window contract](spec/memory/periodic_window.md).

All embedding-based retrieval except standalone **Vector Store** now uses the
existing pinned reranker, including current/historical facts and vector/fact
hybrid components. The candidate pool defaults to 50 per store and is independent
of final retrieval k. Paired hybrids accept per-component candidate overrides.

### Vector Store + Reranker

Select **Vector Store + Reranker** in chat or benchmarks, or use
`MemoryFactory.create_memory_module("vector_store_reranker", candidate_k=50)`.
It first retrieves a cosine-similarity shortlist, then reranks those turns with
`cross-encoder/ms-marco-MiniLM-L6-v2` on CPU. The reranker uses a pinned revision,
loads lazily, and downloads weights on first retrieval if uncached. Reinstall
`requirements.txt` to use the required sentence-transformers 5.x API.

`candidate_k` defaults to 50 and is separate from final retrieval `k` (chat: 5;
benchmark: all shortlisted turns). The candidate pool accepts a positive integer
or `all` in CLI/UI (`None` in Python, `null` in JSON). Set both candidate k and
retrieval k to all to consider every stored turn. Capacity defaults to unlimited.
Chat exposes candidate pool and storage capacity before its first message.

```powershell
py src/Benchmark.py --dataset data/locomo/locomo10.json --output reranker_results.json --modules vector_store_reranker --candidate-k 50 --retrieval-k 8 --memory-context-tokens 2000
```

Long turns are scored in overlapping windows and returned whole. Exports include
both ranking stages and the pinned reranker identity; resume validates its model,
revision, policy, and candidate settings. Local inference adds retrieval latency
without a memory LLM API call. See the [reranker specification](spec/memory/vector_store_reranker.md)
for windowing, score semantics, failure behavior, and limits.

Optional real-model smoke test (downloads weights, no paid API calls):

```bash
python tests/smoke_reranker_memory.py
```

### Recent-window hybrid modes

**Alpha** keeps recent turns and summarizes only evicted turns. **Beta** keeps
recent turns and embeds only evicted turns for later recall. **Gamma** keeps
recent turns and extracts facts from every incoming turn. These complement
Delta, Epsilon, and Zeta, whose components ingest all original turns independently.

```python
memory = MemoryFactory.create_memory_module("beta", max_items=10)
```

Chat exposes an immutable recent-window size before the first message (default
10). The `/get` API accepts it as `window_size`. Standalone sliding-window chat
now supplies its entire retained window. Benchmark Alpha/Beta/Gamma default to
100 recent turns; set `--window-size 10` or choose the window size in the UI.
Standalone sliding-window benchmarks retain the existing default capacity of 10;
`--window-size` is an alias for that capacity and conflicting values are rejected.

Benchmark retrieval k limits only the long-term tier; recent turns remain
candidates independently. Both tiers share the pinned context-token allowance,
including section labels, and whole records can be omitted when they do not fit.
Beta/Gamma stored-record capacity limits their long-term tier separately from
the recent window. Gamma uses current facts in chat and versioned facts in
benchmarks. Existing legacy benchmark reports remain readable but cannot resume
under protocol v3. See the [window hybrid specification](spec/memory/window_hybrid.md).

### Hybrid memory modes

**Delta** combines summarization and vector memory; **Epsilon** combines
summarization and facts; **Zeta** combines vector memory and facts. Both components
independently ingest original conversation turns. They are available in chat and
benchmark selectors, the API, factory, and benchmark CLI.

Hybrids share one context allowance (default 8,000 pinned benchmark tokens), with
configurable shares defaulting to 50/50. Unused space can be used by the other
component. Turns and facts remain whole; summaries can be shortened for context
with explicit truncation tracking. Live hybrid chat also uses the pinned tokenizer,
which downloads on first use if uncached. Configure chat shares before sending
the first message; settings stay fixed for the conversation.

```python
memory = MemoryFactory.create_memory_module(
    "zeta",
    hybrid_shares={"vector_store": 0.6, "fact_store": 0.4},
    memory_context_tokens=2000,
    component_options={
        "vector_store": {"retrieval_k": 8, "max_stored_entries": 100},
        "fact_store": {"retrieval_k": 12, "max_stored_entries": None},
    },
)
```

The same settings are accepted under `memory_options` in chat `/get` requests,
or directly in benchmark `options`. Both fact hybrids preserve current facts
in chat and versioned facts in benchmarks. Summary hybrids preserve batched
summary ingestion while the other store receives individual turns.

```powershell
py src/Benchmark.py --dataset data/locomo/locomo10.json --output delta_results.json --modules delta --memory-context-tokens 2000
py src/Benchmark.py --dataset data/locomo/locomo10.json --output epsilon_results.json --modules epsilon --max-summary-tokens 1000
py src/Benchmark.py --dataset data/locomo/locomo10.json --output zeta_results.json --modules zeta --retrieval-k 8
```

CLI `--hybrid-shares` accepts a JSON object such as
`{"vector_store":0.6,"fact_store":0.4}`; `--component-options` accepts the nested
component configuration shown above (use JSON `null` for Python `None`). Quote
JSON according to your shell. Common k/capacity apply to each record component;
component settings override them. Exports include component usage and evidence
coverage. See the [hybrid specification](spec/memory/hybrid.md) for packing,
transactional writes, diagnostics, and resume behavior.

Use Python 3.12 for the local ML dependencies. Tests mock both embeddings and
model API responses and do not require credentials or a model download:

```bash
python -m unittest discover -s tests -v
```

An optional real-model smoke test downloads the embedding weights on first use
and checks paraphrases, long interactions, and fact retrieval without LLM calls:

```bash
python tests/smoke_semantic_memory.py
```

Existing response latency and token counts describe the agent calls, not all
embedding and fact-extraction work. Memory write failures return the existing
HTTP 503 response; previous stored memory is preserved.

## Controlled LoCoMo comparison (protocol v3)

The benchmark now exposes **Question Only**, **Full Context**, **Sliding Window**,
**Summarization**, **Vector Store**, **Vector Store + Reranker**, **Fact Store**, **Delta**, **Epsilon**, and
**Zeta**, **Alpha**, **Beta**, and **Gamma** as separate conditions.
Live-chat modes retain their existing behavior.

Record-based modules (window/vector/facts) expose retrieval `k` and stored-record
capacity. Summarization exposes only its summary-size limit. All eleven memory
conditions share a configurable context-token allowance (default 8,000). Except
for Compaction, these are fixed, pinned MiniLM tokenizer counts, not exact DeepSeek
tokens. Compaction uses the pinned tokenizer for its DeepSeek provider model.
Tokenizer loading failure stops preparation before paid calls. Actual provider
token usage is separate.

The default `k=all` considers every retained record (for the reranked mode, every shortlisted record); finite k considers only the
first k ranked/recent records. Whole records are packed within the token allowance,
including labels and separators. Oversized candidates are skipped without going
beyond k. Sliding window selects recent turns and supplies them chronologically.
Its default capacity is 10; vector/fact capacity defaults to unlimited. Finite
capacity evicts oldest records, including old fact versions, and exports record
these evictions. Summaries use a token-size limit with explicit truncation tracking.

Full Context supplies the complete conversation and is exempt from the memory
allowance; Question Only supplies no conversation. Both use fresh requests and
retain no memory. The independent conservative whole-request context guard still
applies. The legacy `no_memory` CLI/API alias maps to Full Context by default.

```powershell
python src/Benchmark.py --dataset data/locomo/locomo10.json --output vector_results.json --modules vector_store --retrieval-k 8 --max-stored-entries 100 --memory-context-tokens 2000 --all-conversations --question-limit 0
python src/Benchmark.py --dataset data/locomo/locomo10.json --output summary_results.json --modules summarization --max-summary-tokens 2000 --memory-context-tokens 2000 --all-conversations --question-limit 0
python src/Benchmark.py --dataset data/locomo/locomo10.json --output full_results.json --modules full_context --all-conversations --question-limit 0
python src/Benchmark.py --dataset data/locomo/locomo10.json --output question_results.json --modules question_only --all-conversations --question-limit 0
```

Use `--retrieval-k all` and `--max-stored-entries unlimited` for vector/facts.
Unsupported settings are rejected rather than silently ignored. Summary accepts
neither record capacity nor retrieval k. Settings are saved per run and resume
requires the same protocol, configuration, prompts, question manifest, and tokenizer.

Benchmark facts retain searchable superseded/corrected/retracted assertions with
speaker/status/observation labels and validated dialogue provenance. Corrections
are labelled as corrections, not established historical truth. Session dates
record observation times rather than inferred real-world validity intervals.
Live-chat fact replacement/retraction remains current-state behavior.

New schema-v2 exports report **judged accuracy**, **judge completion**, and
**end-to-end success** (confirmed correct / all selected questions). Judge/answer
failures, context rejection, ingestion-blocked questions, and unattempted questions
remain visible in the denominator. Active/interrupted results are provisional.
Evidence recall for facts measures source provenance coverage, not proof that
extraction preserved all annotated detail. Reports distinguish that basis from
original-turn evidence coverage and report conditional accuracy with group counts.

Legacy schema-v1 reports stay readable and keep their saved metrics. Unambiguous
legacy full-context runs display Full Context; ambiguous inputs retain a legacy
label. Legacy runs cannot resume into v3: start a new run to avoid mixing protocols.
See [benchmark lifecycle and defaults](spec/benchmark/lifecycle.md) and
[the memory component specifications](spec/README.md) for implemented behavior.
The [controlled-comparison plan](plans/controlled_comparison.md) separately records
implementation history, acceptance work, and the proposed experiment sequence.

## Session inspector and LoCoMo QA testing

Use **Memory database** in the chat header to browse stored records in a
database-style table, search record text and metadata, inspect a selected
record, view a turn's exact retrieved context, or inspect timing and token
metrics.
Snapshots do not perform searches, model calls, or embedding work. Vector memory
shows chunk counts rather than embedding arrays; fact memory shows provenance.
**Export JSON** downloads a versioned snapshot with diagnostics.

The browser now retains multiple chats and supports switching between them.
Existing single-chat history is migrated automatically. Server memory and turn
metrics remain process-local: after a restart, browser messages remain visible,
but their sessions cannot continue. Start a new chat instead. Exports are the
supported way to retain diagnostics across restarts.

Timing fields use seconds: `retrieval_seconds`, `agent_seconds` (summed agent API
call durations), `write_seconds`, and `total_seconds` (whole turn). Agent tokens
and memory LLM tokens/call counts are separate. Summary and fact extraction count
as memory LLM work. `null` token usage means unavailable, including failed calls;
embeddings have no API token count. Failed turns retain partial diagnostics.
Stored counts describe the module's logical entries, not embedding chunks.

Session endpoints:

- `GET /api/chats/<chat_id>/diagnostics` returns contents, turns, and totals.
- `GET /api/chats/<chat_id>/export` downloads the same versioned JSON.
- `POST /get` retains its existing response fields and adds `turn_id`. Restored
  clients send `requires_existing: true` to reject silent memory recreation.

Open **Test Benchmark** to use the bundled dataset under `data/` or upload
another LoCoMo JSON dataset, select one memory architecture, conversation IDs
and categories, and launch a run. The default is sliding window, the first
conversation, all categories, and ten questions per conversation. Run separate
jobs to compare architectures. No memory is available as a full-context, zero-storage, zero-retrieval baseline. Each QA
answer uses one direct conversational API call with retrieved context; it does
not use the ReAct loop or write answers back into memory. A separate DeepSeek
judge call evaluates every answer.
A question limit of zero evaluates every matching question. API calls during
benchmark execution use the configured DeepSeek credentials. Only one frontend
benchmark runs at a time; cancellation takes effect between operations.

The same runner is available from the terminal:

```bash
python src/Benchmark.py --dataset /path/to/locomo10.json \
  --output /path/to/results.json --modules sliding_window \
  --sample-ids conv-26 --categories 1 2 3 4 5 --question-limit 10
```

Use actual `sample_id` values from your dataset. Omit `--sample-ids` to use the
first conversation. Use `--all-conversations --question-limit 0` for the full
dataset, or select **All conversations** and set the question limit to zero in
the frontend. The CLI writes partial results if interrupted.

Frontend benchmark snapshots are saved under `instance/benchmark_runs/`.
Completed runs remain available after a server restart. Runs interrupted by a
restart are restored with their last saved partial results and marked
`interrupted`; they are not resumed automatically; use **Resume unfinished work** with the original dataset. Export completed results as
JSON when you need a portable copy.

The protocol directly writes one speaker-labelled, timestamped entry per dataset
turn, in numeric session order, into fresh memory for the selected
module/conversation.
Supplied image captions are included; images are not fetched. Fact extraction
uses a benchmark-only adapter that preserves speaker names and accepts assertions
from both participants. Live chat still extracts only user assertions. Questions
retrieve according to configured k and the shared context-token allowance and use the normal conversational API directly; answers are never
written back.
Ground truth and evidence labels are used only after prediction.

QA scores reproduce the category-specific deterministic rules in the
[upstream evaluator](https://github.com/snap-research/locomo/blob/main/task_eval/evaluation.py):
stemmed token F1, multi-answer F1 for category 1, first semicolon-delimited answer
for category 3, and the upstream abstention phrase check for category 5. The
report also includes normalized exact match, token F1, and a DeepSeek judge score
for correctness, completeness, support, and abstention. Judge failures do not
discard answer metrics. Incomplete/failed predictions are excluded from means
and shown separately. Evidence recall is available for window/vector/full context with dialogue IDs and
nonempty evidence; summary coverage is null and facts use source provenance. DeepSeek supplies the binary semantic correctness judgment.

Exports include dataset SHA-256 (canonicalized parsed JSON), protocol, answer and
judge model identifiers, judge prompt version, module configuration, ingestion
metrics, final memories, question traces, predictions, scores, and failures.
Fixed model names do not imply
provider-version pinning; record exports when comparing runs.

Benchmark endpoints:

- `POST /api/benchmarks`: `{ "dataset": [...], "options": { "module": "sliding_window",
  "sample_ids": [...], "categories": [...], "question_limit": 10 } }`; returns
  `run_id` with HTTP 202.
- `GET /api/benchmarks/<run_id>`: progress and partial results.
- `DELETE /api/benchmarks/<run_id>`: permanently remove a stopped run and its saved files.
- `POST /api/benchmarks/<run_id>/cancel`: requests cooperative cancellation.
- `GET /api/benchmarks/<run_id>/export`: downloads results JSON.
- `GET /api/benchmarks/<run_id>/review`: downloads cases for manual 0–2 rubric ratings.
- `POST /api/benchmarks/<run_id>/review`: imports human ratings and reports judge/human exact agreement.

Tests use mocked models and embeddings and require no paid calls. The new scoring
dependency, NLTK, uses its bundled Porter stemmer; no corpus downloads are needed.

Install `requirements-test.txt` and Node.js 22+ to run the complete unittest
suite. DOM-free JavaScript tests cover history migration, restart blocking,
safe text rendering, inspector views, and saved-run resume/upload behavior.
Result suites additionally cover Compare selection/sorting/tooltips, individual
downloads, duplicate handling, rename/delete boundaries, and named benchmark
exports. See [latest verification scope](UPDATES.md#verification-and-outstanding-work).
They use Node's built-in test runner with no npm dependencies or browser needed.
A missing Node runtime fails the frontend tests instead of silently skipping them.
GitHub Actions installs Python 3.12 and Node.js 22 and runs the full suite with
dummy credentials and offline model settings.

### Binary evaluation with no memory

Run all 10 bundled conversations and all questions in PowerShell:

```powershell
py src/Benchmark.py --dataset data/locomo/locomo10.json --output no_memory_results.json --modules no_memory --all-conversations --question-limit 0
```

Configure `DEEPSEEK_API_KEY` as described above. In Test Benchmark, select **No memory**, **All conversations**, all categories, and question limit **0**.

In benchmarks, **No memory** defaults to a full-context, no-persistent-memory baseline. Each question gets the complete conversation in a new request, with sessions in numeric order and dates, speakers, dialogue IDs, and supplied captions. No chat history, summaries, retrieved passages, or previous answers are reused. The live chat No memory mode still retains nothing.

For the question-only baseline, add `--no-memory-context question_only` or select **Question only** in the benchmark form. Exports distinguish these protocols and record the input mode.

Before each answer call, the runner checks a conservative UTF-8 byte-based token budget plus framing allowance and output reserve. This is not an exact DeepSeek tokenizer count and can reject inputs that would fit. The defaults are a 1,000,000-token context limit and 8,192 output tokens, configurable using `--context-limit` and `--max-output-tokens`. Over-budget requests receive `context_limit_exceeded` without an API call, truncation, summarization, or retrieval. Results include `context_limit_count` separately from incorrect answers.

Answer calls use fixed `deepseek-flash`, thinking enabled, high reasoning effort, and the recorded output limit. Temperature is omitted because thinking mode does not support it. Automatic SDK retries are disabled; the runner applies up to five attempts for transient errors with bounded backoff. Timeout/connection retries can repeat a provider request whose response was lost. Exports save raw answer responses (including API IDs and usage), latency, finish reason, actual prompt tokens when returned, prompt version, and request settings. Length-limited answers remain unscored.

DeepSeek compares each prediction with the ground truth using binary semantic correctness (`correct`: 1 or 0), accepting equivalent wording and date formats. Category 5 is judged as unanswerable. Ground truth is supplied only to the judge. Exports report `accuracy = correct_count / scored_count` per category and overall (weighted by questions). Failed predictions or judge calls remain unscored, with counts reported separately; they are never silently treated as incorrect. Existing F1 and 0?2 diagnostic rubric fields remain available.

### External-memory comparison

Run each strategy separately with identical question selection, prompt, answer model, and decoding settings:

```powershell
py src/Benchmark.py --dataset data/locomo/locomo10.json --output facts_results.json --modules fact_store --all-conversations --question-limit 0
py src/Benchmark.py --dataset data/locomo/locomo10.json --output retrieval_results.json --modules vector_store --all-conversations --question-limit 0
```

Every conversation creates an empty, isolated memory instance. Ingestion preserves labelled, timestamped turns in numeric session order. Summarization updates its rolling summary in batches of up to 20 turns and 12,000 characters, without crossing session boundaries; a single oversized turn is kept intact. Other memory architectures write one turn at a time. This reduces the bundled dataset's summary requests from 5,882 to 399 before answering and judging. The question limit only limits QA, so the selected conversations must still be ingested in full. Questions retrieve whole entries within the configured k and token allowance, use the same answer prompt/settings as the full-context baseline, and never write questions or predictions back. `vector_store` is the original-turn retrieval baseline; `fact_store` and `summarization` transform dialogue into memory representations. Summary/fact extraction model settings and summary batch limits are recorded separately. Batching changes the summary construction protocol and can affect scores. Resuming an older saved run preserves its per-turn ingestion; start a new run to use batching.

Exports include retrieved items with vector ranks/scores and, where applicable, reranker ranks/scores for vector/fact search, ingestion/write latency, session-by-session logical storage growth, final storage size, retrieval/answer latency, API usage, and evidence recall where original dialogue IDs are available. Summary/fact provenance is not treated as proof that an annotated fact survives transformation; evidence recall remains unavailable for those representations. New memory-context counts use the pinned benchmark tokenizer; legacy retrieved budgets are UTF-8 byte proxies. Storage sizes describe text and JSON snapshots, excluding embedding arrays and Python overhead. Monetary costs remain `null` when pricing is unavailable. The `efficiency` report aggregates retrieval budgets, latency, and evidence recall.

### Long benchmark runs and recovery

HTTP 402 means insufficient DeepSeek account balance, not an invalid API key. Top up the account, then use **Resume unfinished work**. HTTP 401 requires correcting the key and restarting the server before resuming. The runner stops on permanent provider errors (400/401/402/403/422) instead of failing all later questions. Transient rate-limit/server/connection/timeout failures receive at most five attempts, a 180-second request timeout, and exponential delays capped at 60 seconds, respecting numeric Retry-After. Retry waits can be cancelled. Exhausted transient failures are saved and the run continues; resume retries those cases.

Every question is checkpointed. CLI runs use the same incremental artifact storage while active and materialize a self-contained JSON output when they stop. Internal checkpoints require their run-owned SQLite sidecar; `Benchmark.py --resume` and the offline inspector can read both internal checkpoints and portable exports. Resume from a saved export:

```powershell
py src/Benchmark.py --dataset data/locomo/locomo10.json --output recovered_results.json --resume results.json
```

Resume validates the dataset hash and model/prompt compatibility, keeps fully scored cases (including incorrect answers), and reuses saved predictions when only judging failed. Failed cases are replaced rather than appended. For archived v3 resumes, compatible completed frozen memory is restored, including vectors and pending state. Incomplete formation without a dependent prediction can be rebuilt; legacy reports without exact-state archives may also rebuild summary/fact memory and incur additional calls. Prior ingestion snapshots are retained for auditing. Full-context/question-only baselines need no memory rebuild. Frontend resume uses the original dataset saved on the server, including after a restart. If that dataset is unavailable, the report requests an upload and validates it against the saved run. API keys remain server-side and are read from `src/.env` (environment variables take precedence).

### Import saved benchmark reports

On **Test Benchmark**, choose **Import results JSON** in the top bar and select a previously exported results file. The browser restores score tables, question details, retrieved evidence, memory snapshots, and timing fields locally without API calls. Older exports display their saved judge rubric; absent binary accuracy or newer metrics remain unavailable. Dataset files and malformed exports receive a clear validation message.

Imported reports are read-only: resume and human-label uploads are disabled.
**Export JSON** downloads the original imported data locally. **Export to Compare
Runs** saves an explicitly named, enriched comparison copy with duplicate choices.
Choose **New benchmark** to return to setup. To view an imported report after
refreshing the page, select the file again. The source file and server runs are
unchanged by saving a comparison copy.

### Live progress, memory review, and background workers

The benchmark sidebar shows **New benchmark** and **Saved runs**. Open a saved run to follow its current progress or export it; interrupted, cancelled, and failed runs can be resumed. Imported exports keep the results layout and display a **Read-only ? Imported report** badge.

Progress counts ingestion turns and question stages separately, reports answered/judged counts, and shows the current conversation and operation. **Review memory before answering** pauses after each conversation is ingested, before its question calls. **Inspect memory** opens the actual store snapshot; for full-context runs it opens the supplied conversation. **Continue evaluation** releases that review pause. Memory extraction may already have used the API. Cancelling also works while reviewing.

To free disk space, choose **Delete** beside a stopped run under **Saved runs**,
then confirm **Delete run**. This permanently removes its saved results, original
dataset copy, worker log, and control files. Cancel active runs and wait until
they stop before deleting. Separately exported/downloaded JSON copies are kept.

**Run in background** is enabled by default in the benchmark form. It launches an independent hidden Python process using the current interpreter and credentials. The run continues if you close the browser or stop the web server terminal. Start the server again and return to **Test Benchmark ? Saved runs** to reconnect. The computer must remain awake; shutdown/reboot terminates workers. Lost workers are marked interrupted and require explicit resume. A global worker lease prevents concurrent background evaluations. Waiting for memory review also keeps the worker alive until continued or cancelled.

Snapshots, the original dataset, control files, and worker logs are stored in the server's `instance/benchmark_runs/` directory. No API key is stored in those files. The original dataset allows resuming after a restart without reuploading it. For older saved runs without a saved dataset, click Resume and use the requested original-dataset upload. Uncheck **Run in background** to use the existing server-thread execution. CLI behavior is unchanged; interactive review is available through the web UI.

The benchmark top bar also has **View saved results**, which lists JSON files
under `data/result/`, including normal nested folders, sorted by displayed
filename. Linked folders are excluded. Upload/manage results through Compare Runs,
or save a named copy with Export to Compare Runs; refresh the dropdown to see
external changes. Selecting a file opens the same read-only report view without
model calls. [Result-library rules](spec/frontend/compare_runs.md#library-upload-and-save-flow)
also define filename preservation, duplicate handling, and the folder boundary.

New benchmark exports contain a self-contained, hash-checked experiment archive:
frozen memory (including vectors/pending state), compaction sources and every
returned candidate, exact answering contexts, requests and prediction links.
Resume reuses compatible frozen memory and preserves original prediction identity.
Use Export results for portability; normal polling omits the archive payloads.
Live runs store immutable audit objects once in a run-owned
`instance/benchmark_runs/<run-id>.artifacts.sqlite3` database. The JSON checkpoint
contains progress and an artifact index, so later saves do not rewrite the full
archive. Keep the database and checkpoint together when backing up internal run
files. **Export JSON** still produces one self-contained, portable JSON file.
Existing inline checkpoints remain readable and migrate on their next save by
an updated worker. Running workers must be stopped cleanly and resumed to load
the optimization; editing source files does not update an already running worker.

All user entrypoints (web, API and CLI) use a fixed maximum of **8 parallel
questions** per conversation. There is no user-selectable worker setting or CLI
flag; client-supplied limits are ignored. New runs and resumed runs use eight
workers, or fewer active tasks when fewer questions remain. Ingestion and local
retrieval stay sequential. Answer and judge API requests overlap after memory
is frozen, and all running questions/checkpoints finish before the next conversation.
Exported cases remain in original question order. Resume preserves saved answers,
contexts and frozen memory, while upgrading older worker limits to eight.
Provider retries remain per question. Fatal provider failures stop new scheduling
and wait for in-flight work. Concurrency remains recorded under
`question_execution`; aggregate processing durations are not elapsed wall time.

Additional runtime optimizations reuse each immutable conversation's source
artifact and compaction source hash across checkpoints. Exact token counts are
cached per run with a bounded content budget (2 MiB, at most 64 texts); tokenizer
identity, prompts and token counts are unchanged. Compaction checkpoints reuse
their inspection snapshot rather than copying an audit archive to discard it.
Final score aggregation copies the case records once without copying audit
payloads. These optimizations retain the existing conversation barrier.
Inspect locally with `python tools/inspect_recording.py path/to/results.json`.
See the [recording contract and workflow](spec/benchmark/experiment_recording.md)
and [research/gap audit](plans/experiment_recording_2026-11-10.md).

For compaction comparison, Compare Runs includes aggregate compression factor,
weighted retained percentage and event latency p95. The offline
`tools/compaction_evaluate.py` workflow prepares/scores evidence-survival annotations
and compares paired campaigns with conversation-clustered confidence intervals.
It never invokes a model or overwrites existing reports. See
[compaction evaluation instructions](spec/benchmark/compaction_evaluation.md).
