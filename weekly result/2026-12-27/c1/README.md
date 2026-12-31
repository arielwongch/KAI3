# C1 | Does following links improve dialogue recall?

27 December 2026 · LoCoMo · 200 questions from ten conversations

**Keep the unlinked retrieval baseline.** Automatically promoting cross-session notes lost five complete evidence sets and gained none. Local adjacency gained two single-mark completions. Its effect on multi-mark completion was zero. The next test should compare a targeted lookup against local adjacency under a fixed total budget.

## Results

A question is complete when its context includes every annotated turn. Of 200 questions, 156 had usable evidence labels. Costs include all 200.

| Policy | Complete /156 | Multiple marks /63 | Marks /290 | Wins / losses vs unlinked | Mean tokens | Pack ms |
|---|---:|---:|---:|---:|---:|---:|
| Unlinked | 103 | 18 | 175 | 0 / 0 | 3,167.03 | 17.47 |
| Cross-session links | 98 | 17 | 169 | 0 / 5 | 3,167.43 | 17.47 |
| Random cross-session links | 98 | 17 | 169 | 0 / 5 | 3,164.85 | 17.51 |
| Local adjacency | 105 | 18 | 180 | 2 / 0 | 3,166.18 | 17.54 |

The linked graph promoted 793 notes across 200 queries. Two newly included marks came directly from promoted notes, on conv-44 question 3 and conv-47 question 4 (zero-based). Both remained incomplete. Reordering displaced eight other marks including four sole supporting turns. The random control changed which notes were added in every context yet lost the same eight marks and the same five completions. This suggests that giving up space in the original ranking explains much of the loss. One random draw cannot establish equivalence between link methods.

Adjacency recovered six marks, five directly via promoted neighbors. One came from the resulting repacking. One prior mark was displaced. This small gain needs fresh validation. All of these results concern source coverage, with no measured change in answer accuracy.

The cross-session graph contained 3,011 notes and 12,040 directed links in 49,625 additional bytes. Construction took 11.12 seconds including initial import on this machine. Parallel workloads can affect timing. Six focused tests passed. All 800 contexts met the token limit and per-case evidence changes reconciled with the unlinked control.

## Design and checks

Following [A-MEM](https://arxiv.org/abs/2502.12110), isolate associations between memories. Each note keeps one or two adjacent turns from the same session with original dialogue IDs. The text is fixed. This is a deterministic link ablation. It omits generated note metadata, model-selected links, evolving notes and online writes.

- Before reading the questions, build one directed graph for each conversation. Score spoken content with sublinear TF-IDF cosine, excluding speaker, date and ID prefixes. Each note points to its four strongest positive matches in other sessions, breaking ties by source order.
- Keep the first ten notes of the [A3 ranking](../../2026-12-21/context-budgets/README.md). Each of its first four seeds promotes its strongest unused neighbor from below rank ten. Append the remaining notes in original order. No recursive expansion.
- Compare against untouched ranking, seeded random cross-session edges with identical outgoing degree, and up to four adjacent notes in the same session. Different controls may have different numbers of eligible promotions. All arms pass exactly the same candidate set to the same chronological pair packer, capped at 3,200 tokens.
- A 64-candidate dry run failed the control replay check. Using full rankings restored all 200 baseline source lists and token counts. No labels enter graph construction, promotion or packing. Check coverage against annotated source IDs only after packing.

The ten histories are reused development data. Question-level paired counts describe this cohort. Multiple questions share histories, so paired p-values are descriptive. Timing covers reordering and packing on cached ranks and excludes original retrieval, answering and judging. Storage measures compact JSON adjacency alone. No API calls, reader scores or production changes.

## Reproduction

From the repository root with the A3 rankings, original dialogue cache and local tokenizer available, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.event_retrieval.LinkedNotes
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_c1_links
~~~

[Summary](summary.csv) · [Case differences](cases.csv) · [Graph costs and fingerprints](graphs.csv)
