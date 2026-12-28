# D5 | Does a second search improve LoCoMo answers?

**Keep fixed 3,200 as the control for the local reader.** Searching twice changed all 80 contexts at almost identical reader cost. It completed one previously incomplete evidence set and broke two. The mean token F1 difference was −0.00147 with a paired 95% interval of [−0.01604, +0.01514]. The [prespecified](protocol.md) +0.02 improvement lies above that interval. These results apply to the 10 reused conversations and this reader.

## Paired results

| Method | Second searches | Complete /80 | Annotated turns /117 | Mean token F1 | F1 wins / losses vs fixed 3,200 | Reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| Fixed 3,200 | 0 | 58 | 86 | 0.17518 | — | 286,025 |
| Always search, 3,200 | 80 | 57 | 82 | 0.17371 | 15 / 15 | 286,122 |
| Selective search, 3,200 | 47 | 57 | 83 | 0.17408 | 7 / 6 | 286,080 |
| Fixed 6,000 | 0 | 62 | 95 | 0.14748 | 15 / 27 | 529,667 |

Complete means every annotated turn reached the reader. Of the 80 paired cases, 56 were complete under both fixed 3,200 and always searching, and 21 were incomplete under both. Of the 30 F1 changes, 28 happened without a change in completeness. Even when both contexts were complete, F1 increased eight times and decreased twelve times. Evidence counts alone miss most of the answer changes.

- **One gain.** In `conv-44-18` the second search restored the missing evidence. The answer went from wrong to full in the blind review. The wide control also had all the evidence and still answered incorrectly.
- **Two losses.** In `conv-48-89` overlap dropped from 0.571 to 0.500. In `conv-50-40` it stayed at 0.353. Neither loss was in the blind sample.
- **Selective search** skipped the only gain and one loss. It kept the loss on `conv-48-89`. Missing question words were a poor trigger for these three cases.

Only the reader cost criterion passed for the primary comparison. Tokens rose 0.034%, within the 5% limit. Complete evidence fell by one, the mean gain missed +0.02 and the interval crossed zero. The interval resamples whole conversations with replacement, using 5,000 paired draws and seed 527. Ten conversations give limited precision.

## Blind review of 20 questions

I graded 46 distinct answers against their questions and references before revealing the method, score or context. Identical answers for a question shared one grade across methods. The 60 method grades below therefore overlap. Sampling took two questions per conversation by hash, giving priority to one list or temporal question where available.

| Method | Full | Partial | Wrong | Ambiguous |
|---|---:|---:|---:|---:|
| Fixed 3,200 | 5 | 3 | 11 | 1 |
| Always search | 6 | 4 | 9 | 1 |
| Fixed 6,000 | 5 | 4 | 11 | 0 |

Always searching changed two grades against fixed 3,200. Besides the full answer above, `conv-26-15` improved from wrong to partial while both contexts lacked annotated evidence. No other grade changed. These are exploratory assistant judgments. Prior exposure to D4 examples was possible. There was no independent human review or source-level check of added claims.

All 14 distinct answers graded full scored below 0.5 F1, with a mean of 0.277. Eleven contained the normalized reference as a phrase. Partial and wrong answers averaged 0.071 and 0.066 respectively. A hard overlap threshold would have rejected every full answer here. Retain overlap for paired comparisons and obtain independent grades for correctness and support before drawing an accuracy conclusion.

## Method and reproduction

Reuse [D4](../d4/README.md)'s 80 questions, initial rankings and two fixed outputs per question. Protect up to 2,400 context tokens, search remaining pairs lexically with the full question, fill with whole pairs and backfill from the original ranking within 3,200 tokens. Present the selected pairs chronologically. Generate 80 new answers with the same local Qwen2.5 0.5B digest, prompt and 48-token output limit. Replay D1's selective rule by choosing between the matching cached outputs. Context budgets use the repository tokenizer. Reader totals include the model's prompt and output tokens.

Always searching took a mean 36.1 ms to prepare the prefix, 17.6 ms to search and 176.5 ms to pack. Selective replay added a 1.0 ms decision and averaged 10.1 ms search and 104.3 ms packing across all 80 questions. Initial ranking and indexing were cached. The fixed controls ran earlier, so reader timings do not establish a speed advantage.

Run from the repository root with the D4 cache and dataset in place. Generation on a cache miss needs the frozen local Ollama model. The packet script writes the hidden choices and blank grading sheet under `instance/d5`. Keep separate copies of new grades. The audit uses the recorded [labels](labels.csv) tied to the original answers. Regrade changed outputs before comparing them.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/d5_lookup.py
venv/Scripts/python.exe experiments/archive_memory/d5_packet.py
venv/Scripts/python.exe experiments/archive_memory/d5_audit.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d5_lookup
~~~

[Run settings](freeze.json) · [Per-question metrics](cases.csv) · [Aggregates](summary.csv) · [Grades by method](review.csv)

## Next test

Separate selection from search. Compare the unchanged ranking with a version that repacks the same candidates, then add targeted retrieval only for events missing from the first page. Keep prompt, budget, reader and questions paired. Include every evidence gain and loss in a separate source audit alongside a random blind sample so rare regressions receive review without biasing the sample.
