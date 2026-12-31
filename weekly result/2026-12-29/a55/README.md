# A55 | Two slots for uncovered question terms

**Keep the A53 raw control.** Both policies completed 45 of 64 histories with 138 of 173 marked messages. All 45 previously complete cases survived. Zero paired wins and zero losses fall short of the [advance rule](../architecture-fixes.md). This offline replay reused all 64 LongMemEval S development histories, with no exclusions, new histories, paid calls or reader generation. It measures evidence coverage only.

| Stage | Four nearby | Two nearby plus search |
|---|---:|---:|
| Hidden clues proposed out of 13 | 6 | 5 |
| Hidden clues shortlisted / individually feasible / packed | 3 / 3 / 3 | 3 / 3 / 3 |
| All 81 initially absent clues shortlisted / individually feasible / packed | 58 / 58 / 49 | 59 / 59 / 49 |
| Cases with all clues in initial context plus shortlist | 50 | 51 |
| Cases with a feasible complete pack | 49 | 50 |
| Cases complete in chosen pack | 45 | 45 |
| Reader tokens across 64 cases | 181,284 | 181,291 |

Proposal sets changed on 47 histories, shortlists on two and the final pack on one. Search surfaced no new hidden clue. It dropped position 451 on gpt4_59c863d7, which had already failed the control shortlist. Discovery remains the first gap for eight hidden clues. On gpt4_2f8be40d, removing proposal 98 freed a shortlist slot for existing candidate 424. A complete pack then fit, but selection picked 56, 61 and 96. Inspect the packing objective for that case separately.

## Method and audit

Keep the first two A53 proposals. Remove terms represented anywhere in the initial context from the question terms. Count distinct remaining matches per pair over the full history. Give each eligible user message the best count within two pairs in its own session, divided by one plus pair distance. Break positive ties chronologically, skip initial and existing pool messages, deduplicate, and fill vacancies in A53 order. Each policy scores four independent messages per history using the same pinned CPU model, 256 scores each. The split cache hashes model revision, question and ordered candidate IDs and text. The control reuses A53 scores.

Keep eight shortlist entries and the original eviction, term preservation, 800 incoming and 3,200 raw and rendered token limits. Both packs are chosen before inspecting evidence. The replay checks every control pack against A53. In [clues.csv](clues.csv), positions are zero-based. Existing pool messages bypass proposals. Individual feasibility means some valid pack contains that clue. In [cases.csv](cases.csv), feasibility requires every clue together. Proposal positions preserve rank. Other positions follow history order.

Added search averaged 46.329 ms per case. The [summary](summary.csv) includes cached score timings from separate runs. Split averaged 280.421 ms including an 8,304 ms first batch with model loading and warm-up, about 153 ms excluding it. The archived control averaged 139.568 ms after warm-up. These are descriptive, with different load conditions.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_a55_search
venv/Scripts/python.exe -m experiments.retrieval.UncoveredTermSearch
~~~

Requires the local source, tokenizer and archived retrieval caches. Reruns reuse [split scores](scores.json) and remeasure search time.
