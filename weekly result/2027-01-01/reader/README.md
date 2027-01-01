# Which part of the concise prompt helps?

**The neutral instruction is the only candidate to advance under the prespecified rule.** It produced eight supported full answers out of 20, gaining two and losing none against the original. The combined prompt led on token overlap but tied the original on supported answers, with three gains and three losses. Keep existing defaults until a larger independent comparison.

| Prompt | Full by reference | Full and supported | Gains / losses vs original | Token F1 | Output tokens | Total reader tokens | Clipped |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original D4 | 8 | 6 | — | 0.318 | 413 | 71,713 | 3 |
| Neutral | 8 | 8 | 2 / 0 | 0.353 | 368 | 70,828 | 2 |
| Speaker and time checks | 6 | 6 | 2 / 2 | 0.336 | 335 | 71,135 | 1 |
| Value only | 6 | 5 | 3 / 4 | 0.477 | 164 | 71,364 | 0 |
| Both, round 8 | 7 | 6 | 3 / 3 | 0.492 | 167 | 71,707 | 0 |

## Why the scores diverged

- **Neutral's two gains.** On `conv-49-114`, the original included an extra palette knife absent from D10:11 and stopped mid-list. Neutral named the four supplies. On `conv-50-146` it retained the modifier “classic” in the genre. Neutral also misattributed Gina's internship to Jon. The original's internship answer had the right person but the context did not establish the question's May 23 date.
- **Brevity.** Adding value-only wording to neutral gained two and lost five supported answers. Adding it to the speaker and time prompt gained two and lost two. Both versions improved F1. For the two cats, both short prompts returned one age without the names. The shorter responses did recover the movie genres and the cactus painting.
- **Explicit checking.** Adding speaker and time instructions to neutral lost two supported answers and gained none. Adding the same instruction to value-only recovered one fantasy-interest answer. The results depend on the surrounding wording.
- **Cost.** The combined output was 246 tokens shorter than D4 across 20 answers. Extra prompt instructions left only six tokens of total savings. No arm saved 5%.

## Design and limits

[Protocol](protocol.md) and [frozen prompts and selection](freeze.json). Two questions per previously used conversation were selected in deterministic order after excluding the D4 cohort and its known prior questions. All five arms received the same dated paired fusion context at a 3,200-token cap. Sixteen of 20 had complete annotated evidence. The local Qwen2.5 0.5B digest and generation settings matched D4, including the 48-token answer limit. Generation order rotated. Each answer was sampled once. The 100 outputs share 20 inputs.

A separate assistant saw only the questions, references and 66 distinct anonymized outputs. I checked all 19 distinct full grades against visible dialogue. Short outputs can reveal the instruction style. Support requires the relevant time and subject to be established. The May 27 internship announcement does not establish May 23. Accepting that date as given would raise the original to seven and introduce a loss for neutral. No human adjudication was performed.

The small development sample gives only two favorable changes for neutral. It also reuses histories. A follow-up should separate single-value queries from multi-item lists and repeat the neutral comparison on unseen histories. Keep the May 23 case in a separate reference-ambiguity audit.

## Replay

From the repository root with the pinned local models, source dataset and answer caches, run the following to rebuild contexts and validate bindings, grades and citation IDs. The replay does not generate answers. The generation command is `python -m experiments.reader.PromptFactors --generate` for a new run with local Ollama. Use a separate cache and output folder for a new study because recorded timings and answers are locked.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='3'
venv/Scripts/python.exe -m experiments.evaluation.PromptReview
~~~

[Metrics](summary.csv) · [Per-input rows](cases.csv) · [Bindings](answers.json) · [Blind grades](grades.csv) · [Support](support.csv) · [Joined grades](review.csv) · [Counts](grades_by_prompt.csv) · [Paired changes](changes.csv)
