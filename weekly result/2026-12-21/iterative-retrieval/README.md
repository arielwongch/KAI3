# A5 | Does a second search justify replacing evidence?

**Keep the existing paired retriever.** None of the three local second passes matched 6,000-token evidence coverage. Only original-question lexical search improved on 3,200 on LongMemEval, and the gain was small. It regressed on LoCoMo. Production settings are unchanged.

## Complete evidence sets

A hit means every cited LoCoMo turn or every marked LongMemEval message is present. Among 200 and 50 development questions, 156 and 42 respectively have eligible annotations. The multiple-source columns restrict these to questions with at least two marked turns. Changes in parentheses count newly complete and newly incomplete sets versus 3,200.

| Method | LoCoMo /156 | Multiple /63 | LongMemEval /42 | Multiple /19 | Extra ms per question, LoCoMo / LongMemEval |
|---|---:|---:|---:|---:|---:|
| Pairs 3,200 | 103 | 18 | 26 | 8 | — |
| Pairs 6,000 | 114 (+11/−0) | 25 | 36 (+10/−0) | 16 | — |
| Original question, lexical | 96 (+3/−10) | 16 | 29 (+4/−1) | 11 | 210 / 324 |
| Adjacent pairs | 100 (+5/−8) | 18 | 25 (+0/−1) | 7 | 34 / 41 |
| Query feedback | 95 (+3/−11) | 17 | 26 (+1/−1) | 8 | 209 / 317 |

**Answer accuracy remains open.** The [A3](../context-budgets/README.md) and [A4](../longmemeval/README.md) readers scored 131/200 and 42/50 at 3,200, then 142/200 and 45/50 at 6,000. Automatic approval review blocked sending questions and excerpts to DeepSeek for paid planning. This local experiment made zero provider calls. We did not evaluate model-generated queries, new answers, abstention, reader latency or API cost. Evidence annotations can omit alternative support. These are repeated development cohorts, and the LongMemEval lexical change has two-sided paired p = 0.375.

## What worked and why

- **LoCoMo rewards some local context.** Neighbors recovered 13 marked turns and displaced 13. Three of five newly complete sets were incomplete even at 6,000. Local adjacency can find evidence outside a deeper ranking, but applying it broadly broke eight previously complete sets. On the 24 priority checks it swapped two wins for two losses.
- **LongMemEval benefits were concentrated in questions requiring multiple messages.** Original-query search found all missing clues in six of 16 misses. Two of those lost another required clue during repacking. Four became complete and one previously complete case broke. Neighbors recovered zero marked messages. Query feedback reduced the six discoveries to three, so the new terms and weights together weakened retrieval here.
- **Discovery limits LoCoMo.** Even a hypothetical union retaining every original pair plus the new feedback pairs would complete just three of 53 misses. Better replacement alone cannot close the 11-question coverage gap with 6,000 using these candidates.

## Method and next test

Replay the frozen hybrid rankings, preserve the highest-ranked prefix up to 2,400 tokens (always retain the first pair), reserve up to 800 for unseen whole pairs, then backfill from the old tail. Deduplicate by pair, restore chronological order and recount the joined text. The maximum observed across 750 new contexts was 3,195. Original-query BM25 searches dated pairs. Feedback doubles query weights for terms seen fewer than twice across the top five retained first-pass pairs and adds up to four distinctive recurring terms. Neighbors inspect the following and preceding pairs in the same session for those five seeds. Timings include local candidate generation, rebuilding lexical statistics where used and repacking, excluding shared first-pass work. Labels enter only during scoring.

**Next experiment** — Keep the original context when no candidate adds a new question term, date or entity linked to a top pair. Compare a 400-token conditional swap against this fixed 800-token policy using identical candidate lists. Track newly complete and broken sets separately. Also test candidates from the 6,000 ranking to distinguish search quality from replacement quality. Freeze on development data before evaluating new histories. Require reader accuracy and abstention checks before adoption.

## Reproduce locally

With the existing A3/A4 caches, datasets and provider tokenizer installed, run from the repository root.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/iterative.py
venv/Scripts/python.exe experiments/archive_memory/iterative_audit.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

40 tests passed. [Summary and paired tests](summary.csv) · [Discovery versus eviction](discovery.csv) · [Per-question results](cases.csv) · [Implementation](../../../experiments/archive_memory/iterative.py). Local selected IDs are under instance/iterative.
