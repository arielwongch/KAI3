# C3 | Do local neighbors transfer to unseen answer conversations?

27 December 2026 · LongMemEval S · 36 held-out cases

**Keep unmodified paired retrieval.** The rule that helped on C2 changed just two contexts here. It gained and lost zero marked messages. The fixed policy missed its improvement criterion. A tie with almost no intervention provides little evidence about the value of session context in general.

| Group | Baseline complete | Adjacent complete | Marks in either | Pairs promoted | Packs changed |
|---|---:|---:|---:|---:|---:|
| Temporal reasoning | 4/12 | 4/12 | 16/24 | 31 | 1 |
| Single-session user | 11/12 | 11/12 | 11/12 | 20 | 1 |
| Knowledge updates | 10/12 | 10/12 | 22/24 | 32 | 0 |
| **Overall** | **25/36** | **25/36** | **49/60** | **83** | **2** |

Mean evidence tokens were 3,154.8 without promotion and 3,154.1 with promotion. All 36 paired completion outcomes were identical.

## Why it stalled

- **Placement.** A baseline context held five to ten pairs (mean 6.58). Adjacency inserts neighbors after rank ten. Of 83 promoted pairs absent from the original context, only two fit. They displaced one pair each on `66f24dbb` and `gpt4_468eb064`.
- **Discovery.** None of the 83 candidates contained any of the eleven missing marks. Moving those exact promotions earlier would still offer zero missing evidence directly. Eight of the eleven missing marks came from temporal questions.
- **Transfer limit.** One of the 60 marked turns repeated verbatim in an earlier, otherwise distinct session. Dropping that already-complete case (`3b6f954b`) leaves both policies at 24/35 and 48/59 marks.

**Next.** Before changing the promotion position, measure how many missing temporal clues can be reached by expanding to all neighbors of any retrieved pair in the same session. Separate cases that require discovering a new session. Only test an adaptive position based on remaining tokens where the candidates contain useful evidence. Keep the original fusion and fixed C2 rule as controls.

## Transfer design

[C2](../c2/README.md) improved evidence coverage from 122 to 129 of 163 annotated questions on ten reused LoCoMo conversations. This transfer keeps the same policy and changes the corpus. LongMemEval S covers different users, tasks, distractors and message lengths. A direct comparison of percentages between corpora would mix those differences.

- We froze the inclusion order and policy hash in [cohort.json](cohort.json) before retrieval. Prior assignments cover 348 of 500 LongMemEval S question IDs, including A41, earlier exclusions and the A26 reserves. We excluded those question families and duplicate normalized questions. In each of three question types we took 12 eligible histories by a fixed hash order. This is a balanced pilot. It does not estimate benchmark-wide coverage.
- Each selected answer session was new by ID and by the complete normalized role-and-content sequence, including comparison against previous distractors. We also barred a selected case's answer session from any other selected history. **The distractors overlap.** Every selected history shares some session text with prior inputs, ranging from 7 to 25 distinct session contents. We could not obtain entirely disjoint histories in this corpus. The test concerns transfer to unseen answer conversations.
- The baseline ranks chronological dialogue pairs by the original fusion of keyword and MiniLM similarity. As in C2, adjacency preserves the first ten ranked pairs. For each of the first four anchors, it promotes up to one unseen same-session pair, preferring offsets −1, +1, −2, +2 in that order. The packer admits whole pairs that fit under 3,200 raw tokens and restores chronological order. Separate session occurrences never merge.
- The frozen success condition requires a net increase in complete cases and no decline in any group. A complete case retains every marked evidence turn. Labels enter cohort screening and evaluation only. No reader, paid service or answer grading was used. The exact paired p-value is descriptive on this small sample.

## Reproduction

Run from the repository root with the local LongMemEval S source, A26/A41 manifests, cached tokenizer and local MiniLM model. The first run builds local ranking files in `instance/c3`. Subsequent runs reuse identity-checked rankings.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe -m experiments.event_retrieval.LinkTransfer
venv/Scripts/python.exe -m experiments.event_retrieval.CheckLinkTransfer
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_c3_transfer test_c1_links test_c2_selective
~~~

[Summary](summary.csv) · [Cases](cases.csv) · [Promotion and capacity checks](capacity.csv) · [Implementation](../../../experiments/event_retrieval/LinkTransfer.py) · [Independent check](../../../experiments/event_retrieval/CheckLinkTransfer.py)


All 15 focused tests passed. A separate audit reconstructed the 72 contexts from cached rankings, checked session overlap and measured candidate admission under the token cap.
