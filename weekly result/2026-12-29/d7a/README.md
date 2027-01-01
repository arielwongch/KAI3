# D7a | Can the actual input support the answer?

Completed 31 December 2026. **Keep the fixed 3,200-token control.** The new source reviewer found four fully correct and supported answers out of 20 for both fixed retrieval and lookup. This is a tie in a selected development sample. It cannot establish equivalence.

## Method

The [protocol](protocol.md) keeps [D6](../d6/README.md) correctness grades locked. We reconstructed each dated reader input, including speaker names and image captions, and verified every original input hash. The 59 distinct question-answer combinations yielded 69 distinct input-specific judgments. A separate assistant inspected the source packet using question-specific searches within the visible turns. The packet hid methods, reference answers, prior labels and scores. The assistant could still infer context size. This was a targeted source check, without independent human calibration or an exhaustive reading of every turn.

| Sample of 20 per method | Full reference grade | Supported among full | Unverified among full | Contradicted among full |
|---|---:|---:|---:|---:|
| Fixed 3,200 | 5 | 4 | 1 | 0 |
| Fixed 6,000 | 4 | 3 | 1 | 0 |
| Search at 3,200 | 5 | 4 | 0 | 1 |

Across all 69 inputs the source reviewer labeled 26 supported, 13 contradicted and 30 unverified. These counts include the nine selected transition rows. A supported statement can fail to answer the question. Use the paired sample table for comparisons.

## Disagreements with D6

D6 checked extra visible sources for full answers. Among these 20 rows, 17 source verdicts agreed. Both sets remain in [comparison.csv](comparison.csv). The following judgments explain the other three.

- **Speaker attribution, sample.** For lookup on `conv-41-139`, D28:11 supports John's renovation. D27:4 attributes the shelter inquiry to Maria. The new reviewer calls the attribution contradicted. D6 called it unverified. Both reject full support. Preserve the severity disagreement since a report by Maria alone cannot exclude similar behavior by John.
- **Implicit subject, sample.** Fixed retrieval on `conv-42-79` includes the third-one exchange at D12:13–14 but lacks the immediately preceding turn. D6 inferred screenplays from other sessions. The second reviewer considered that link uncertain. Count it as unverified in this pass and retain the ambiguity for human review.
- **Missing time qualifier, transition.** On `conv-50-40`, both methods had D20:8 with the artists. Only the fixed 3,200 input included D20:5 explicitly asking about childhood among these two methods. This supports the new unverified verdict for lookup. D6 overstated what the retained artist names established.

## Separate D5 transition audit

Fixed 3,200 produced two full supported answers on the three selected questions. Lookup matched all three references but had direct support for only one. The second snake name in `conv-48-89` survived through D14:4 and its image caption. The breeder inference on `conv-44-18` remains uncertain. The childhood qualifier above explains the third case. Fixed 6,000 had one full supported answer. Keep these cases out of the 20-question comparison.

**Next** use targeted tests for missing time anchors and cross-speaker additions. Compare a concise reader only after fixing the support rubric for implicit subjects. Preserve names, qualifiers and source links separately.

## Reproduction

Run from the root with the frozen D4 and D5 caches, LoCoMo data and D6 grades. Raw inputs stay under ignored `instance/d7a`. The inspector lists questions or accepts one or more question-number and regex filters. The audit checks label coverage and citation visibility. It does not automate semantic decisions.

~~~powershell
venv/Scripts/python.exe -m experiments.evaluation.SourceReview prepare
venv/Scripts/python.exe -m experiments.evaluation.InspectSources
venv/Scripts/python.exe -m experiments.evaluation.SourceReview audit
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d7_sources test_d6_review
~~~

[Bindings](freeze.json) · [Input index](index.csv) · [Judgments](support.csv) · [Summary](summary.csv)
