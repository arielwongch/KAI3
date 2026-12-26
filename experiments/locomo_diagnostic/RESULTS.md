# LoCoMo diagnostic results, 20 December 2026

**Keep dated notes experimental.** The repeated control and dated arm used nearly identical mean reader budgets. Dated notes cost 35% more construction tokens and yielded three fewer correct answers. There is no evidence here to promote the change.

## Matched evaluation

Each arm answered the same 200 new questions on ten previously used histories. All 800 answers were judged. The derived sample deliberately balances categories. Its aggregate accuracy is specific to this sample. Full context is a reference with unrestricted history. The two plain compactors use recent_b. Dated adds a requested 15% allocation within that prompt, with the same total limit. Both repeated arms use a 6,400-token trigger. Each compactor uses a 50% target and 8,000-token reader cap.

| Arm | Overall | Answerable | Temporal | Adversarial | Mean reader tokens | Write tokens | Rewrites |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | 153/200 | 113/159 | 32/41 | 40/41 | separate tokenizer | 0 | 0 |
| Once | 85/200 | 45/159 | 9/41 | 40/41 | 1,472 | 413,216 | 10 |
| Repeated | 81/200 | 42/159 | 9/41 | 39/41 | 3,232 | 532,287 | 55 |
| Dated | 78/200 | 37/159 | 8/41 | 41/41 | 3,226 | 717,668 | 57 |

- Dated vs repeated had 14 wins and 17 losses, improving four conversations, tying one and losing five. Temporal wins/losses were 3/4, or 2/4 excluding conversations 41 and 44. The historical temporal advantage of once did not recur here.
- The practical gap is recall. With evidence only in the first half of raw dialogue turns, full / once / repeated / dated scored 45 / 19 / 9 / 7 of 59. With only second-half evidence they scored 47 / 14 / 22 / 22 of 57. Both halves scored 19 / 11 / 10 / 7 of 40. Three answerable questions lack evidence IDs. This is a descriptive association. Category, difficulty and raw recent turns can all affect it.
- Actual weighted output/input ratios were 4.33%, 12.08% and 15.16% for once, repeated and dated. Repeated ratios count intermediate summaries again. The prompt requests 45% of the target as its initial working goal. At a nominal 50%, that is about 22.5% of the input before rounding. There were no compaction retries.
- Dated headings parsed in 57/57 outputs. Dated sections used 32.9% of requested working tokens and 48.8% of actual output. Only 5/111 distinct first-rewrite dialogue IDs per history remained visible in the final reader contexts. A surviving ID can describe a different fact from the same turn. Missing IDs do not establish semantic loss. The 15% allocation was advisory.
- These are single builds on ten histories with a model judge. No significance claim. Timings reflect concurrent API use and are descriptive. Write tokens include input and output, excluding answering and judging. Full-context reader counts in metrics.json use the benchmark tokenizer. Compactors use the provider tokenizer.

## Next test

First isolate budget use. Replay frozen compaction inputs with the same model and content instructions, varying only the requested working goal. Compare measured length, verified date/qualifier survival and unsupported claims. Then compare a fixed-size original-turn retrieval supplement with an equal-token summary-only control. Deduct retrieved text from the same reader budget. Log evidence coverage before reading, storage, lookup latency and answerable accuracy by evidence age. Keep adversarial accuracy separate. Use new histories for confirmation.

## Reproduction

The original data and all complete reports are under instance/locomo_diagnostic locally. Keep those reports separate from new builds. See [historical review](review.md), [paired results](paired.csv) and [metrics](metrics.json).

Run prepare.py to derive dataset.json from data/locomo/locomo10.json. The following commands run paid builds from the repository root in a fresh output directory after preparation. The dated launcher applies its template in its own process before importing Benchmark. It leaves production code unchanged.

```powershell
$d = 'instance/locomo_diagnostic'
python src/Benchmark.py --dataset "$d/dataset.json" --output "$d/full_context.json" --all-conversations --question-limit 20 --modules full_context
foreach ($mode in 'one_shot','repeated') {
    python src/Benchmark.py --dataset "$d/dataset.json" --output "$d/$mode.json" --all-conversations --question-limit 20 --modules compaction --compaction-mode $mode --retain-percent 50 --compaction-trigger-tokens 6400 --memory-context-tokens 8000
}
python experiments/locomo_diagnostic/dated.py
```

Offline analysis with the existing reports uses the following commands.

```powershell
python experiments/locomo_diagnostic/trace.py
python experiments/locomo_diagnostic/compare.py
python experiments/locomo_diagnostic/notes.py
```
