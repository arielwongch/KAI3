# D6 | Do correct answers survive evidence changes?

29 December 2026 · LoCoMo · Cached D4 and D5 answers

**Keep fixed 3,200 as the local control.** Both fixed 3,200 and always searching received five full grades on the 20-question sample. Search gained one and lost one. The gain included a detail from the wrong speaker. Both answers that lost annotated evidence in the separate transition audit still had support elsewhere in the reader input.

## Blind sample

The [protocol](protocol.md) excludes the 20 questions in [D5's review](../../2026-12-28/d5/README.md) and all three changes in annotation completeness. One transition was already in D5's sample. We took two of the remaining questions per conversation in deterministic hash order. These 20 questions are newly reviewed, drawn from the same 80 previously evaluated questions. This sample deliberately excludes transitions and cannot estimate accuracy across all 80.

| Method | All marks visible | Full | Partial | Wrong | Ambiguous | Full gains / losses | Full with cited marked turns | Full after wider source check |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Fixed 3,200 | 13 | 5 | 0 | 14 | 1 | — | 4 | 5 |
| Fixed 6,000 | 15 | 4 | 2 | 13 | 1 | 2 / 3 | 2 | 3 |
| Always search at 3,200 | 13 | 5 | 1 | 13 | 1 | 1 / 1 | 3 | 4 |

The first pass showed the question, reference and distinct answers in hidden order. Identical answers for a question share a code. Two separately prompted assistant graders agreed on **50/51** distinct grades and all full versus non-full decisions. The only disagreement was `c4820372c13e`. A starting year alone left the duration unclear to the second grader. The dated June 2023 source says the friendship already spanned four years, ruling out a 2023 start. Keep the first grade of wrong. Both graders are assistants, with shared model biases possible. The source review was performed by one assistant. These are provisional judgments.

The second pass checked every distinct answer against the dated text of the annotated turns. A supported answer can still be incomplete. The penultimate column requires a full grade, support for all material claims and visibility of the cited turns in that method's input. In a separate **post-hoc check**, I inspected unresolved full grades against other text and image captions available to the reader. The last column counts full grades with support after that check. No grade was rewritten.

### What changed

- **Search gain, `conv-41-139`.** The answer correctly identifies the community center renovation in D28:11. It then attributes a shelter inquiry to John. The relevant account in D27:4 belongs to Maria. A reference match can conceal a speaker error.
- **Search loss, `conv-42-79`.** The fixed reader had the exchange confirming a third screenplay in D12:13–14 even though it lacked two earlier annotations. Lookup lost the exchange and answered two. Neither context contained every marked message.
- **Extra evidence, `conv-50-105`.** The marked message D16:20 mentions a finish without the color. D16:19 and D16:21 give the color. The other descriptions appear in D16:13–14. All three inputs included these unmarked details.
- **Wider context, `conv-44-31`.** The answer covers walking and hiking, then adds a vet visit and a completed beach trip. D15:3 describes another speaker's vet visit. D20:1 describes a future plan. The full reference grade overstates source support.

## All three D5 transitions, scored separately

| Question | Fixed → lookup, all marks | Full grade | Source finding |
|---|---|---|---|
| `conv-44-18` | No → yes | Wrong → full | D2:1 names Pixie. D11:4 mentions a nearby breeder months later without explicitly connecting the two. The reference match is plausible but unverified. |
| `conv-48-89` | Yes → no | Full → full | D2:22 disappeared. D2:20 still names Susie, and the reader has Seraphim with a snake image caption in D14:4. |
| `conv-50-40` | Yes → no | Full → full | The missing D20:6 supplies road-trip context. The retained D20:8 names both requested artists. |

These examples establish that other supporting evidence was available. They cannot identify which turns caused a generated answer. The transition packet was graded separately by the primary assistant, who had previously seen the D5 gain. No inference about population frequency follows from these three selected cases.

## Reproduction

Run from the repository root with the original local D4 and D5 caches and LoCoMo file. The D5 audit reconstructs inputs and verifies prior metrics. D6 issues no model requests. The first two stages write local packets to `instance/d6` and verify the [input](freeze.json) and [primary rating](ratings.json) hashes. For a new reviewer expose only the blind packet initially. The final stage checks code coverage and validates supplementary turn IDs against each affected input. Changed answers require fresh ratings.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe -m experiments.reader.SearchAudit
venv/Scripts/python.exe -m experiments.evaluation.AnswerReview blind
venv/Scripts/python.exe -m experiments.evaluation.AnswerReview sources
venv/Scripts/python.exe -m experiments.evaluation.AnswerReview audit
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_d6_review
~~~

[Primary grades](grades.csv) · [Second grades](second.csv) · [Marked sources](support.csv) · [Supplementary checks](context.csv) · [Full answers](full.csv) · [Per-method review](review.csv) · [Primary summary](summary.csv) · [Second summary](second_summary.csv)

**Next** compare a concise answer with the existing response on identical inputs. Check each factual claim against the named speaker and time, and score whether the requested information survives. Have a human adjudicate ambiguous links and suspected cross-speaker additions before relying on these grades for policy selection.
