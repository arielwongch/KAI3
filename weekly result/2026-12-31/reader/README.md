# Concise answers on fixed LoCoMo contexts

**Advance the prompt to a fresh comparison.** On the 20-question development sample it produced six full answers supported by visible evidence versus four for the original. Both gains came from one conversation each. This is too little evidence for a default change.

## Matched local run

The [protocol](protocol.md) reuses the 80 fixed 3,200-token contexts and cached [D4](../../2026-12-28/d4/README.md) answers. Input hashes matched after reconstructing the speaker, date, dialogue and image captions. We generated one new answer per question on local Ollama with the same Qwen2.5 0.5B digest, settings and 48-token output cap. Only the system message changed. It combines a value-only response instruction with speaker and time checks. This run cannot separate those effects.

| Metric across 80 questions | Original | Concise |
|---|---:|---:|
| Complete evidence | 58 | 58 |
| Mean token F1 | 0.1752 | 0.3375 |
| Normalized exact matches | 1 | 13 |
| Contains normalized reference phrase | 24 | 19 |
| Hit output limit | 4 | 4 |
| Output tokens | 1,602 | 848 |
| Prompt plus output tokens | 286,025 | 286,231 |

The new output was shorter on 63 questions. Token F1 rose on 37 and fell on 17. Of the 37 gains, 33 had shorter outputs. The extra system instructions offset all 754 saved output tokens. Treat the overlap gain cautiously. The normalized reference disappeared seven times and appeared twice. No latency or financial savings are claimed.

## Blind review

A separate assistant graded the 37 distinct responses to the [D6](../../2026-12-29/d6/README.md) sample in hidden method order with only questions and references. I then checked the 11 distinct full grades against visible dialogue. The model's style can suggest which prompt was used. This is a reused, selected sample, with no human calibration. Support for non-full answers was not graded.

| Method | Full | Partial | Wrong | Ambiguous | Full and supported |
|---|---:|---:|---:|---:|---:|
| Original | 5 | 0 | 14 | 1 | 4 |
| Concise | 6 | 0 | 13 | 1 | 6 |

- **Community project, conv-41-139.** The concise answer names the center renovation described by John in D28:11, avoiding the unrelated shelter activity.
- **Trail discoveries, conv-42-19.** D8:4 and D11:3 describe two occasions. D14:19 is a plan. The numeral 2 answers the question, but F1 gives no credit against “twice”.
- **Screenplay count, conv-42-79.** The original matches the reference and the new answer is wrong. As in [D7a](../../2026-12-29/d7a/README.md), the original's count depends on interpreting an unspecified third item. Counting that as supported would make the comparison five versus six with one loss, failing the no-loss criterion. This judgment matters to the decision.

Next compare brevity alone, speaker and time instructions alone, and both together on unused histories. Predeclare how to grade implied subjects, numeric paraphrases and overprecise dates. Keep the primary metric as supported correctness and track total tokens.

## Replay

The first command verifies the cached answers and input bindings and joins the saved reviews offline. To generate missing answers on a machine with the pinned local model, run `python -m experiments.reader.ConciseAnswers --generate` first. The answer lock includes original timings, so a new generation requires a separate study folder and a new review. Raw inputs stay under `instance/concise_reader`.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe -m experiments.evaluation.ConciseReview
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_concise_answers
~~~

[Settings](freeze.json) · [Answer bindings](answers.json) · [Metrics](summary.csv) · [Cases](cases.csv) · [Grades](grades.csv) · [Citations](support.csv) · [Paired review](review.csv)
