# KAI3 weekly results | 20 December 2026

**Follow-up completed.** [Searchable archive results](archive-memory/README.md) show paired retrieval scored 130/200 vs 81/200 for repeated compaction. Use paired turns as the next experimental baseline. Dated notes remain experimental. Production behavior is unchanged.

## What we did

- Reviewed six historical LoCoMo compaction runs and traced 24 disagreements between one-shot and repeated compaction at 50% retention. We found both lost evidence and reader errors.
- Selected 200 previously unused questions from the same ten conversations, covering all five categories. The earlier sample had no adversarial questions and only two single-hop questions.
- Ran four conditions on those same questions with DeepSeek Flash. All 800 answers were judged. The two plain compactors used the current recent_b prompt. V1 added dated events with speaker, source ID, reporting date and original time phrase.
- Compared accuracy, construction costs and performance by the location of supporting evidence.

| Condition | Overall | Answerable | Temporal | Adversarial | Write tokens |
|---|---:|---:|---:|---:|---:|
| Full context | 153/200 | 113/159 | 32/41 | 40/41 | 0 |
| One-shot 50% | 85/200 | 45/159 | 9/41 | 40/41 | 413,216 |
| Repeated 50% | 81/200 | 42/159 | 9/41 | 39/41 | 532,287 |
| Repeated with dated notes | 78/200 | 37/159 | 8/41 | 41/41 | 717,668 |

## Conclusions

**Older evidence was harder to recover after repeated rewrites.** On 59 questions supported entirely by the first half of a conversation, one-shot got 19 right, repeated got 9 and V1 got 7. On 57 questions supported entirely by the second half, the scores were 14, 22 and 22. The historical temporal advantage for one-shot did not recur.

**V1 cost more without improving recall.** Against repeated compaction, V1 gained 14 answers and lost 17 while using 35% more write tokens. Dated notes occupied 48.8% of generated text. Only 5 of 111 source IDs from first rewrites appeared in the final reader contexts. A missing ID does not prove the fact disappeared.

**The 50% setting overstates actual retention.** One-shot retained 4.33% of input tokens, repeated 12.08% and V1 15.16%, weighted across operations. The prompt initially asks for 45% of the configured target. Repeated ratios count intermediate summaries each time they are rewritten.

These are single builds on ten shared histories with a model judge. Treat the results as diagnostic. The new question mix also makes direct comparison to older aggregate scores unreliable.

## Original follow-up plan (retrieval comparison completed)

1. **Test the working budget first (V1.1).** Replay identical inputs, varying only the requested length. Measure actual output, preserved dates and qualifiers, unsupported claims and token cost.
2. **Test original-turn retrieval (V3).** Give a summary plus retrieved turns the same total reader budget as a summary alone. Track whether the source evidence reaches the reader, especially for early events. Measure retrieval latency and storage.
3. **Confirm before adoption.** Repeat promising conditions on independent histories. Require better answerable recall across conversations, check adversarial abstention separately and report the additional cost.

## Supporting files

- [Detailed results and reproduction instructions](RESULTS.md)
- [Review of 24 historical disagreements](review.md)
- [Paired scores by category, evidence location and conversation](paired.csv)
- [Token and timing metrics](metrics.json)
- [Experiment code](../../experiments/locomo_diagnostic/)

The four raw model reports remain in the local instance/locomo_diagnostic directory.


## Additional architecture comparison

[Neighbor windows, MMR and graph retrieval](archive-extensions/README.md) scored 124, 125 and 124 out of 200. Paired retrieval remains the experimental baseline at 130/200.
