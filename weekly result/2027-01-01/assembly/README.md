# Can a cited draft improve list answers?

**Drop the two-pass draft from consideration for this reader.** All three approaches failed all eight complete lists and all eight abstention checks. The draft used 2.32 times the neutral reader tokens and missed three more required items. No method gained or lost a full answer relative to another.

| Method | Missing of 20 | Stale extras | Other list extras | Unknown-question extras | Total tokens | Clipped calls |
|---|---:|---:|---:|---:|---:|---:|
| Neutral | 12 | 3 | 3 | 14 | 4,486 | 0 |
| Resolve corrections | 12 | 1 | 2 | 14 | 5,173 | 5 |
| Draft then resolve | 15 | 4 | 2 | 13 | 10,417 | 0 |

The correction instruction alone reduced erroneous list additions in this sample, yet five responses hit the 48-token limit. For the suitcase, the reader mixed up cleaned and replaced parts. For the meteor watch, every arm named Kit instead of the two drivers. Each unanswerable question asked about a related event or role absent from the dialogue. These controls exposed guessing even when the reader could see every turn.

## Why the draft failed

The extractor produced 42 lines with in-range turn numbers. Only eight contained an item string found literally in the cited text. Nine lines exactly matched the prompt examples, including apple examples on questions about pottery and buses. Only five of 20 required items appeared verbatim as draft items across answerable cases. Literal checks can miss paraphrases and cannot establish whether a statement was later superseded.

A [follow-up](example_metrics.json) removed the examples from extraction only. All 16 [raw outputs](example_check.json) used numbered lists instead of the requested vertical-bar format. Zero parsed citations measures format failure. No new final answers were scored. Next, supply source IDs in code and ask for a constrained choice per turn, including an explicit irrelevant option. Measure item recall and false positives before paying for another answer pass.

## Reproduction and limits

An independent agent wrote [eight synthetic histories](histories.json). We froze the [protocol](protocol.md) and [settings](freeze.json) before running local Qwen2.5 0.5B. A separate agent reviewed [44 distinct responses](blind.json) blind to method. Its [grades](grades.csv) accept “wheels” for rear wheels and treat bare number lists as omissions. Counts depend on those judgments. This small study with one automated reviewer cannot establish performance on natural histories or larger models.

Run from the repository root with the project environment. Both commands replay archived responses offline. The first validates the 64 [calls](responses.json), [case mappings](cases.json) and [hashes](answers.json) and rebuilds the [paired summary](summary.json). The second checks the additional 16 calls.

~~~powershell
python -m experiments.reader.ListAssembly
python -m experiments.reader.DraftCitations
~~~
