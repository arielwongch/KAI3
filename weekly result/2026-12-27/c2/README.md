# C2 | Selective links on new LoCoMo questions

27 December 2026 · 200 questions across ten previously used conversations

**Keep same-session neighbors as the next control.** Selective cross-session links changed 55 packs but recovered and displaced zero marked turns. They failed the prespecified comparison. Adjacency improved by seven complete sets, with gains in seven conversations and losses in two. Its two-sided paired p-value was 0.0654. Treat this as promising evidence for replication.

| Policy | Complete /163 | Multi-mark /43 | Marks /235 | Wins / losses | Mean tokens |
|---|---:|---:|---:|---:|---:|
| Unmodified fusion | 122 | 18 | 172 | 0 / 0 | 3168 |
| Fixed cross-session links | 119 | 17 | 171 | 0 / 3 | 3169 |
| Within-session neighbors | 129 | 19 | 181 | 9 / 2 | 3168 |
| Selective cross-session links | 122 | 18 | 172 | 0 / 0 | 3169 |
| D1 selective lexical search | 122 | 18 | 173 | 1 / 1 | 3167 |

## What changed

- Of 795 fixed link promotions, two incoming marks came from promoted pairs. Neither completed a question. Three existing marks were lost, all from previously complete contexts. The query filter reduced promotions to 119. It avoided those losses but also missed both incoming clues.
- Neighbor promotion retrieved 11 marks from promoted pairs while losing two elsewhere. Six of the seven net gains came from single-mark questions. Only one additional multi-mark set was complete. The benefit looks more like local context recovery than connecting distant evidence.
- D1 searched 102 times. It restored completeness on `conv-49` question 62 and lost it on `conv-41` question 29. Adjacency preserved that loss case but missed the gain. Even hindsight choice between the two individual outputs could improve on adjacency by only three questions, including avoiding its two losses.
- Literal scoring retains two missing dialogue IDs in the source annotations. `conv-47` question 38 requires absent `D4:36`. `conv-50` question 69 requires `D30:05`, while `D30:5` exists and every method retrieved it. Normalizing the latter would add one completion to every arm without changing the differences.

**Next test.** Separate the effect of temporal proximity from that of semantic similarity. Compare preceding-only, following-only and equally sized random within-session expansions with the current adjacency policy, and stratify by whether the evidence crosses sessions. Keep independent histories for confirmation before making claims about answer accuracy.

## How we ran it

We [froze the protocol](protocol.md) before scoring. The 200 questions are disjoint from A3/C1/D1 after case and whitespace normalization. They use the same ten LoCoMo histories, so this tests different wording and questions within familiar conversations. The selection gives every history equal weight. It does not claim these histories or questions were unused by every earlier project.

All five methods use the same fresh fusion ranking, the same whole dialogue pairs and the same 3,200-token limit. The first three reproduce [C1](../c1/README.md) policies. The selective arm retains the first ten positions, then promotes at most one cross-session note from each of the first four anchors. To qualify, the neighbor must share one content term from the question with the anchor and supply another missing from the anchor. A note can pass that check even if another retrieved pair already contains the term. [D1](../d1/README.md) searches with the full question if any content term is absent from its first 2,400 tokens. The controller uses no answer labels.

Complete means the selected turns include every annotated dialogue ID. Adversarial and unmarked cases contribute to token and change counts only. Sign tests in the summary are two-sided comparisons with unmodified ranking. They are descriptive given the small number of histories, clustered questions and multiple arms. No model answered questions and no paid service was used.

## Reproduce from the repository root

Use the local LoCoMo data, A3 manifest, MiniLM model and tokenizer. The main command generates an ignored `instance/c2/rankings.json` for replay. The checker rebuilds evidence scores from the added and removed source IDs. All 1,000 contexts passed the checks and 15 focused tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
$env:OPENBLAS_NUM_THREADS='1'
venv/Scripts/python.exe -m experiments.event_retrieval.SelectiveLinks
venv/Scripts/python.exe -m experiments.event_retrieval.CheckSelectiveLinks
$env:PYTHONPATH='src;tests'
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe -m unittest test_c2_selective test_c1_links test_d1_active_lookup
~~~

[Cases and changed source IDs](cases.csv) · [Summary and paired tests](summary.csv) · [Selection code](../../../experiments/event_retrieval/SelectiveLinks.py)
