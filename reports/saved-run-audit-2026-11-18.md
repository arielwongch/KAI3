# Saved-run and result audit - 2026-11-18

The data is usable for historical exploration, but the whole library should not be treated as one controlled, directly comparable experiment. The current memory implementations support the recorded architecture families; several historical configurations now have different defaults or retrieval behavior. Exact retention targets, automatic comparability validation, and large full-report delivery need additional work.

## Scope and limits

- Read all 25 portable result exports, all 26 LoCoMo saved snapshots, six separate small fixture snapshots, and 30 saved input files (87 primary files).
- Checked 32 summary signatures, seven SQLite databases with read-only integrity checks, 23 worker logs, and one backup (63 sidecar files).
- Recomputed comparison metrics and validated recording objects/references wherever an archive exists. No available archive failed validation; no input dataset hash mismatch, SQLite integrity error, or source-change-during-read was found.
- All 25 exports refer to the same bundled dataset hash. All contain 100 case records; 23 have 100 valid binary judgments and two have 99.
- Nineteen exports have no exact-state archive; five omit the selected-question manifest; 17 lack a complete conservative setup fingerprint. These are limitations of historical provenance, not evidence that the JSON is corrupt.
- No original result, checkpoint, input, database, or log was modified. No worker, paid model call, rerun, or server was started. Application behavior was not changed.
- This audit validates recorded structure, provenance, accounting, and implementation behavior. It does not manually rejudge all semantic answers or prove that summarization preserved every fact.

## Findings and proposed fixes

### 1. Experimental coverage does not match a full LoCoMo evaluation

The configured prefix selects 100 of 1,986 questions: 43 temporal, 41 multi-hop, 14 open-domain, two single-hop, and zero adversarial. The config lists categories 1-5, but the prefix selection occurs after filtering and does not guarantee category coverage. A score from these runs cannot establish adversarial performance or representative single-hop performance.

**Proposed fix:** label these as a 100-question prefix pilot. For a full evaluation use `question_limit=0`; for a smaller study introduce a deterministic, versioned stratified question manifest shared by all conditions. Preserve selection IDs and report coverage prominently. Do not silently change the default sampling behind an existing run. Use paired comparisons with conversation-level uncertainty and independent repeated runs for claims about small score differences.

### 2. Four export names do not describe their recorded execution

| File label | Recorded execution | Proposed correction |
| --- | --- | --- |
| `beta_k=10` | `window_size=100`; exactly 105 retrieved entries per question (100 recent plus five recalled records) | Label as window 100 / recall 5 / legacy policy, or rerun with an explicit intended window 10. |
| `vector_reranker_k=10,3` | Run `49d6a4ef...`, candidate pool 20, final k 5; five records actually retrieved | Label as candidates 20 / final k 5. |
| `vector_reranker_k=20,5` | Run `4a6d901d...`, candidate pool 10, final k 3; three records actually retrieved | Label as candidates 10 / final k 3. |
| `summarization_turn=1` | `memory_batch_settings={max_chars:12000,max_turns:20}`; e.g. 419 ingested turns and 28 memory calls for conv-26 | Label as batched summary, up to 20 turns / 12,000 characters / session boundary. For per-turn updates rerun with batch size 1. |

**Proposed fix:** derive display labels from effective configuration and save a source-ID/condition manifest. Swap conflicting filenames through temporary names without overwriting either file. Preserve historical configuration and IDs; do not edit settings or judgments to make them agree with filenames. The current automatic filename warning in `ResultAnalysis.py` only recognizes windowed-summary names and does not catch these four cases.

### 3. Two reranker exports are stale after successful judge-only recovery

| Export | Missing judgment in export | Saved run now contains | Accuracy change |
| --- | --- | --- | --- |
| `vector_reranker_k=20,5` | conv-41, question index 8; invalid judge rationale/uncertainty | `correct=0`, no judge error; prediction reused | 29/99 = 29.29% becomes 29/100 = 29%. |
| `vector_reranker_k=50,10` | conv-49, question index 7; invalid judge rationale/uncertainty | `correct=0`, no judge error; prediction reused | 47/99 = 47.47% becomes 47/100 = 47%. |

**Proposed fix:** re-export these two already-repaired saved runs. This needs no new paid judgment. Preserve the old exports or their digests for lineage, and show an export-staleness badge when a saved source is newer. Same run ID proves lineage, not that a portable export is the latest snapshot.

Of 21 export/saved-run pairs with the same ID, 15 have identical audited config, cases, outcomes, dataset and manifest digests. Six have case-digest differences: the two real judgment updates above, one derived answer-token field in the 50% one-shot compaction export, and three windowed-summary exports with equivalent keyed case content in a different serialized representation/order. The latter four do not change predictions or correctness. Alpha, Beta, Gamma, and standalone summary exports have no matching saved snapshot in either inspected store.

### 4. Requested compaction percentages are ceilings, not achieved retention levels

| One-shot condition | Weighted final retained tokens | Judged accuracy |
| --- | --- | --- |
| Requested 25% | 8.61% | 55% |
| Requested 50% | 11.85% | 61% |
| Requested 75% | 10.15% | 51% |

`Compaction.py` accepts complete valid outputs under the acceptance limit; it does not require outputs to approach that limit. The three arms therefore do not form a measured 25/50/75% retention sweep. Output token ratios also do not measure semantic information retention.

The 75% repeated run additionally contains two tokenizer identities, 340 logical attempts, and 25 failed/uncommitted events across recorded builds. These are historical costs, not 25 currently failed conversations. Its aggregate single-tokenizer ratios are correctly withheld where identities are mixed. All six compaction exports have 100 valid judgments and passed archive validation.

**Proposed fix:** keep the label "requested retain limit" and plot measured final-cohort ratios alongside it. Add an under-utilization warning. If the scientific hypothesis requires near-target output length, define and version an explicit utilization acceptance rule and rerun the treatments; do not pad summaries or relabel old runs as exact retention. Keep repeated operation ratios separate from one-shot full-source ratios.

### 5. A single chart can currently mix unequal experimental conditions

The ordinary controlled memory runs generally use a 2,000-token allowance; compaction uses 8,000; the standalone sliding-window export records 20,000; several legacy modes have no dedicated recorded allowance. Generic memory uses the benchmark MiniLM tokenizer while new compaction uses a DeepSeek tokenizer; equal numeric token counts across vocabularies do not establish equal text/context capacity. Legacy Alpha/Beta/Gamma/summary also lack exact supplied-context measurements in all 100 cases each. The six legacy exports with missing context counts include the two baselines.

For example, current Beta uses a reranked long-term store and defaults a missing candidate pool to 50, while the old Beta records a plain vector-store long-term configuration. Current Gamma enforces versioned facts; the old run does not record that setting. Current normalizers add context/summary limits and other settings to several old runs. All 25 export configs are accepted by current option normalization, but 11 normalize differently. Acceptance is not reproduction of historical execution.

**Proposed fix:** create a versioned comparison-cohort identity for dataset and exact question IDs, answer/judge settings and prompts, protocol, and context measurement policy. Keep architecture/treatment settings separate. Display concrete comparability warnings before interpreting cross-cohort charts. Run new experiments under frozen current settings and a common context accounting policy. Keep unavailable historical measurements unavailable rather than treating them as zero.

The compact index supports current charts, but `ComparisonIndex.REPORT_FIELDS` currently omits several fields needed for this stronger check: protocol version, dataset/workload hashes, answer/judge settings and prompt hashes, and tokenizer identity. Add a small dedicated provenance/cohort block to the index; full archived case data is unnecessary for comparability checks.

### 6. Saved history depends on the launch method

With `Flask.run` mocked, importing `app` selected `src/instance/benchmark_runs` (six small one/fixture-dataset snapshots), while running the script selected `instance/benchmark_runs` (26 LoCoMo snapshots). This is reproducible from `Flask(__name__)` and implicit instance-path discovery. It can make real runs or cross-workspace matches appear to disappear.

**Proposed fix:** construct Flask with one explicit absolute instance path under the repository root, and derive all stores from that path. Inventory and back up both stores before a deliberate migration. Keep fixture data in temporary test directories. Do not delete the second store automatically. The comparison cache already has an explicit repository-root location, so its path fix does not resolve the separate benchmark-store issue.

### 7. Epsilon is an incomplete run, not an architecture-quality result

Run `3c9a5c6c-43bc-4b1c-9b51-d35407439ee1` failed with an explicit provider HTTP 402 insufficient-balance error. It has 100 selected questions, 50 case rows, only 20 valid judgments, 30 missing predictions, and 50 selected questions without case rows. Its 13 correct judgments give 65% judged accuracy but only 13% end-to-end success over the selected workload. Do not rank its 65% against completed 100-question arms.

**Proposed fix:** show it as incomplete with separate selected/answered/judged counts. Restore provider balance before further paid work, then perform a dry-run compatibility check. Resume only under compatible frozen settings; otherwise start a new labeled current-protocol run and preserve the partial result. Current code rejects incompatible legacy resumes; do not remove those checks to force completion.

### 8. Historical memory exhaustion and remaining report-view scaling limits

The 50% one-shot worker log contains a historical `MemoryError` in `persist()->snapshot()->deepcopy(self.result)`. Its present snapshot/export is completed and valid, so that log is evidence of a recovered incident, not current corruption. Current checkpoint persistence uses `Recording.checkpoint_view` and SQLite-backed immutable artifacts, addressing the exact full-copy checkpoint path in that trace.

Warm Compare Runs now uses the compact index. However, a cold/rebuilt index still parses/enriches full exports, and opening a portable full report calls `/api/results/file?analysis=1`, which returns its entire archive. The largest export is about 569 MB. The full-report browser path therefore retains a scaling risk even though chart selection no longer downloads full runs.

**Proposed fix:** update index entries from already-enriched reports at export/import time, build missing entries in a background task with progress, and provide a paginated/lightweight report-view API with lazy artifact fetching. Keep complete raw archives available as explicit downloads. Do not remove failed-attempt artifacts merely to shrink an experiment record.

## Current implementation support

| Intended use | Assessment |
| --- | --- |
| Question-only and full-context controls | Supported; legacy no-memory aliases need clear condition labels. Full-context is intentionally exempt from the memory budget. |
| Sliding-window, vector, reranked-vector retrieval | Supported. The 2% sliding-window accuracy is not evidence of a software failure: it used the last ten turns and about 550 measured context tokens on average. A requested k is a cap; whole-record token packing can admit fewer records. |
| Summary and Alpha | Supported for current batching/window/budget rules. The old summary label does not establish per-turn updates. Reproducing old character-bounded behavior requires preserved settings/version. |
| Beta and Gamma | Supported as current window-plus-reranked-store architectures. Historical behavior is not equivalent merely because the architecture name matches. |
| Delta/Epsilon/Zeta | Current independent paired-store paths and transactions pass offline tests. Epsilon has a provider-balance failure in the data, not proof that its memory algorithm is unsupported. Zeta has no production result in this inventory. |
| Periodic windowed summaries/facts | Current update/flush and context-packing paths pass tests. Only periodic summaries have production exports here. At a 2,000-token budget, window 50 need not supply all 50 turns; observed means of 18.6 retrieved representations are expected budget packing. |
| One-shot and repeated compaction | Supported for measured token ceilings, retries, atomic state changes, and recorded costs. Not an exact percentage-of-information guarantee. Mixed historical tokenizers require stratified reporting. |
| Saved-result exploration and current metric charts | Supported, with partial/unknown coverage respected. Full portable report loading remains expensive for large archives. |
| Defensible cross-architecture scientific ranking | Needs matched cohorts, sampling/coverage repair, stale-export refresh, and clearer condition labels. Existing warnings and exact-setup badges do not establish experimental comparability. |
| Exact historical resume | Conditional on protocol/hash/state compatibility and available archives. Legacy-readable does not imply safely resumable. |

## Verification

149 offline tests passed across window hybrids (11), independent hybrids (10), hybrid integration (10), context-budget regressions (9), compaction (56), compaction evaluation (22), periodic memory (13), reranked vectors (12), and binary baselines/evaluation (6). Fake models/tokenizers/providers are used by these tests. A deliberately injected reranker-unavailable error appeared in one test log and that test passed; it is not an audited production incident.

Core structural audit command:

```powershell
.\venv\Scripts\python.exe tools/audit_saved_results.py --output reports/saved-run-audit-2026-11-18.json
```

The machine-readable report also includes supplementary per-export retrieval distributions, sidecar checks, sampling counts, and the mocked launch-path reproduction from this audit. Rerunning the core command rebuilds the primary structural results.

## Recommended implementation order

1. Fix the absolute benchmark-store path and add a launch-method regression test.
2. Create a condition manifest, refresh the two stale reranker exports from saved runs, and correct the four misleading display labels without changing historical results.
3. Add cohort/provenance and freshness blocks to the compact index and expose incompatibility and completion warnings in Compare Runs.
4. Present requested versus actual compaction retention clearly; define a new policy only if near-target length is part of the intended experiment.
5. Plan a balanced/full-question matched campaign under frozen current settings; only then budget new model runs.
6. Improve cold-index generation and full-report delivery for large archives.

Implementation references: [app.py](../src/app.py), [ComparisonIndex.py](../src/ComparisonIndex.py), [Benchmark.py](../src/Benchmark.py), [MemoryFactory.py](../src/MemoryFactory.py), [WindowHybridMemory.py](../src/WindowHybridMemory.py), [Reranker.py](../src/Reranker.py), [Compaction.py](../src/Compaction.py), and [ExperimentRecording.py](../src/ExperimentRecording.py).

## Export inventory

Accuracy below is the valid-judgment denominator in the current portable export; it is not a completion-adjusted success rate.

| Export | Correct / judged | Context allowance | Main flags |
| --- | --- | --- | --- |
| `locomo-results(alpha_k=100).json` | 39 / 100 | not recorded / baseline | partial provenance |
| `locomo-results(beta_k=10).json` | 29 / 100 | not recorded / baseline | filename_window_mismatch, partial provenance |
| `locomo-results(Compaction_25%_one_shot).json` | 55 / 100 | 8000 | no structural anomaly |
| `locomo-results(Compaction_25%_repeated).json` | 36 / 100 | 8000 | no structural anomaly |
| `locomo-results(Compaction_50%_one_shot).json` | 61 / 100 | 8000 | no structural anomaly |
| `locomo-results(Compaction_50%_repeated).json` | 51 / 100 | 8000 | no structural anomaly |
| `locomo-results(Compaction_75%_one_shot).json` | 51 / 100 | 8000 | no structural anomaly |
| `locomo-results(Compaction_75%_repeated).json` | 46 / 100 | 8000 | no structural anomaly |
| `locomo-results(delta_k=10).json` | 49 / 100 | 2000 | partial provenance |
| `locomo-results(delta_k=20).json` | 50 / 100 | 2000 | partial provenance |
| `locomo-results(delta_k=50).json` | 51 / 100 | 2000 | partial provenance |
| `locomo-results(full_context).json` | 72 / 100 | not recorded / baseline | partial provenance |
| `locomo-results(gamma_k=100).json` | 38 / 100 | not recorded / baseline | partial provenance |
| `locomo-results(question_only).json` | 0 / 100 | not recorded / baseline | partial provenance |
| `locomo-results(sliding_window_k=10).json` | 2 / 100 | 20000 | partial provenance |
| `locomo-results(summarization_turn=1).json` | 39 / 100 | not recorded / baseline | batch label mismatch, partial provenance |
| `locomo-results(vector_k=10).json` | 30 / 100 | 2000 | partial provenance |
| `locomo-results(vector_k=20).json` | 40 / 100 | 2000 | partial provenance |
| `locomo-results(vector_k=50).json` | 47 / 100 | 2000 | partial provenance |
| `locomo-results(vector_reranker_k=10,3).json` | 35 / 100 | 2000 | filename_reranker_pair_mismatch, partial provenance |
| `locomo-results(vector_reranker_k=20,5).json` | 29 / 99 | 2000 | unjudged_cases, filename_reranker_pair_mismatch, partial provenance |
| `locomo-results(vector_reranker_k=50,10).json` | 47 / 99 | 2000 | unjudged_cases, partial provenance |
| `locomo-results(windowed_summary_k=10).json` | 36 / 100 | 2000 | no structural anomaly |
| `locomo-results(windowed_summary_k=20).json` | 34 / 100 | 2000 | no structural anomaly |
| `locomo-results(windowed_summary_k=50).json` | 35 / 100 | 2000 | no structural anomaly |

Machine-readable evidence: [saved-run-audit-2026-11-18.json](saved-run-audit-2026-11-18.json).
