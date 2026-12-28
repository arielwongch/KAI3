# D4 | Fresh answers under adaptive initial context budgets

28 December 2026 · LoCoMo · 80 questions · 160 local answers

**Keep 3,200 tokens as the control for this reader.** Both adaptive policies cleared the [frozen comparison](freeze.json) with 6,000 tokens. The fixed smaller budget used fewer tokens and produced a higher mean token F1 than either adaptive policy. This is evidence against paying for this particular routing strategy with this reader. It does not establish an optimal budget for stronger readers.

| Policy | Wide /80 | Complete evidence /80 | Exact matches /80 | Mean token F1 | Reader tokens | Saved vs wide |
|---|---:|---:|---:|---:|---:|---:|
| Fixed 3,200 | 0 | 58 | 1 | 0.1752 | 286,025 | 46.0% |
| Fixed 6,000 | 80 | 62 | 0 | 0.1475 | 529,667 | — |
| D1 missing-word rule | 47 | 59 | 1 | 0.1641 | 429,368 | 18.9% |
| D3 learned rule | 34 | 60 | 1 | 0.1664 | 389,544 | 26.5% |

## What changed

The primary D1 rule used 3,200 tokens when all content terms were present on the first page. Otherwise it selected 6,000. Relative to always widening, it improved token F1 on 13 questions and reduced it on seven. Its mean difference was +0.0166. An exploratory 95% paired bootstrap interval across the ten conversations was approximately −0.0024 to +0.0367 (5,000 resamples, seed 418). The decision gate required a mean no more than 0.02 below wide and at least 15% fewer total reader tokens. Passing this point-estimate threshold does not establish superiority.

Four questions gained complete evidence when moving from 3,200 to 6,000. One improved in F1, one worsened and two tied. Among the 15 temporal questions the complete count was 12 at either cap, while mean F1 fell from 0.234 to 0.124. More context can give a small reader additional distractors. This experiment cannot separate distraction from generation and scoring effects.

## Scoring limits

Qwen2.5 0.5B often replied in sentences despite the short-answer prompt. For example, one response included the correct duration inside a full sentence. Other responses identified the wrong event. Token overlap penalizes extra words, and an exact match alone misses correct paraphrases. The repository's token F1 takes the best reference variant, including individual comma-separated items for category 1. The [summary](summary.csv) also reports whole-reference F1. These are automatic text comparisons. No semantic judge or human ratings were used.

Two [post-hoc checks](sensitivity.csv) retained the same ordering. Restricting to the 71 questions where neither response reached the generation limit gave 0.187 F1 at 3,200 versus 0.155 at 6,000. On all 80, the full normalized reference appeared as a contiguous phrase in 24 small-context answers and 17 wide-context answers. Phrase inclusion can still credit a denial or an answer containing contradictory text.

## Design and verification

- We excluded 489 distinct normalized question texts from the local saved benchmark cases, the prior diagnostic sample and C2. We selected eight distinct answerable questions per conversation by a fixed hash order, requiring an answer and nonempty evidence. The ten histories are reused. The results do not test new users, adversarial questions or paraphrase leakage.
- We used the same paired MiniLM and BM25 ranking at both caps. Each question received two greedy local generations, alternating which cap ran first. The model saw only its question and packed dialogue. The generation limit was 48 tokens. We retained length-limited responses in the primary scores.
- The selector saw only the first 2,400-token page of the smaller retrieval. The learned policy reused [D3](../../2026-12-27/d3/README.md) training examples, excluding the current conversation. Both decisions were computed before generation. D4 changes the initial context width and performs no second search. We replayed the chosen answer from the two budget arms. We report what each policy would cost separately.
- Retrieval budgets use the repository's pinned tokenizer. Reader totals use Ollama's reported prompt and output counts for Qwen. Costs exclude indexing, routing and evaluation. [D3's historical replay](../../2026-12-27/d3/README.md#exploratory-answer-replay) used a different reader, question set and judge. Its correctness counts are not comparable with these F1 values.
- The audit repacked both contexts, verified input hashes, caps and routing decisions, then scored all 320 policy rows. Raw dialogue and answers remain in local caches. The [case table](cases.csv) contains IDs and metrics.

## Next

Blindly rate a sample of paired answers for factual support, completeness and wrong-event errors, with separate labels for verbosity. On a new cohort compare two fixed budgets first. Advance an adaptive rule only if it offers a useful trade-off against both fixed controls.

## Reproduction

Run from the repository root with the original local LoCoMo data, previous benchmark caches, C2 rankings, D3 training rows, local tokenizer and embedding model. Use the Ollama model digest recorded in the freeze. Existing per-question generation caches are reused.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/d4_answers.py
venv/Scripts/python.exe experiments/archive_memory/d4_audit.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d4_answers
~~~

[Generator](../../../experiments/archive_memory/d4_answers.py) · [Scorer](../../../experiments/archive_memory/d4_audit.py) · [Tests](../../../tests/test_d4_answers.py)
