# D2 | Does a local reader know when to search?

27 December 2026 · LoCoMo and LongMemEval S · 450 decisions

**The primary reader requested another search on all 450 questions.** It reproduced the always-search arm, adding roughly 0.42 seconds per decision at the median. Keep explicit controls in any follow-up. This result is specific to the small local model, prompt and output format tested here.

## Main evaluation

| Cohort | Single pass | Always search | D1 rule | Qwen request | Qwen searches | Median decision ms |
|---|---:|---:|---:|---:|---:|---:|
| LoCoMo, original | 103/156 | 102/156 | 104/156 | 102/156 | 200/200 | 419 |
| LongMemEval S | 26/42 | 30/42 | 29/42 | 30/42 | 50/50 | 416 |
| LoCoMo, C2 follow-up | 122/163 | 123/163 | 122/163 | 123/163 | 200/200 | 430 |

Completion requires every marked turn in the final context. Costs and requests cover all questions, including those without usable annotations. The follow-up excludes the earlier LoCoMo question texts and reuses the ten conversations. The two missing annotation IDs in C2 remain in the denominator.

We gave Qwen2.5 0.5B the question and only the chronological first page of up to 2,400 evidence tokens through local Ollama. Its structured Boolean selects the full-question lexical lookup or the original ranking for the remaining space. The two outcomes come from [D1](../d1/README.md). We chose the outcome offline using the model's request. No reference answers, evidence marks or later pages reached the model. We checked request identities and first-page costs against the frozen inputs. On the new cohort, both single and selective results matched [C2](../c2/README.md) on calls, tokens and evidence counts.

The 3,200-token cap applies to **final evidence**. This design incurs an additional decision prompt. Ollama reported 1,173,540 prompt and 3,192 output tokens across the primary run, counted with Qwen's tokenizer. The first local request timed out during cold start, then succeeded on retry. The reported decision times include successful requests only. Search times are local measurements from the reused controls. On the follow-up, searching every time cost about 18 ms per question compared with a median 430 ms just to decide. The model saved zero calls.

## Exploratory check

On four pairs of short synthetic snippets, each with the answer present and absent, the same prompt requested every search (4/8 correct). Asking instead whether the archive contained sufficient evidence and inverting that Boolean scored 7/8. This changes both prompt and schema. It does not isolate a single cause.

We then tried the revised prompt on the same 200 C2 questions. It requested 126 searches, saving 74. Complete evidence fell from 123 to 122 of 163 (one loss, no gains versus always searching). D1's deterministic rule reached the same 122 with 102 searches and no extra model prompt. The revised format changed behavior without improving coverage. Its prompt tokens and inference time cost more than the searches it avoided. Exploratory latency uses cached server durations, while the main evaluation uses client wall time.

## Comparing local and distant evidence

On the 163 annotated follow-up cases, C2 adjacency completed 129. The primary D2 lookup completed 123. They shared 120 successes. Nine were unique to adjacency and three to lookup. A label-aware choice between those two outputs could reach 132/163. This bound would leave just three additional opportunities over adjacency. It is not a measured policy. Verify a cheap choice of search versus neighboring context on new conversations before adding more inference.

## Reproduction

Run after D1 and C2, with their caches, the local tokenizer and Ollama serving the exact model in [freeze.json](freeze.json) on loopback. The primary and exploratory requests are cached under ignored instance/d2 paths. Cache checks bind decisions to the model and input text. GPU and software differences can affect generation and latency.

~~~powershell
ollama pull qwen2.5:0.5b
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/d2_reader.py
venv/Scripts/python.exe experiments/archive_memory/d2_reader.py --fresh
venv/Scripts/python.exe experiments/archive_memory/d2_audit.py --prepare
venv/Scripts/python.exe experiments/archive_memory/d2_audit.py
venv/Scripts/python.exe experiments/archive_memory/d2_sanity.py
venv/Scripts/python.exe experiments/archive_memory/d2_exploratory.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d2_reader
~~~

[Primary cases](cases.csv) · [Summary](summary.csv) · [New controls](fresh-controls.csv) · [Short probes](sanity.csv) · [Exploratory cases](exploratory.csv) · [Exploratory summary](exploratory-summary.csv)
