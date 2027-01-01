# Three additional retrieval designs | 20 December 2026

**Keep adjacent pairs as the baseline.** None of the three additions improved overall QA or retrieval of scattered evidence. The small score differences warrant replication before changing the ranking policy.

## Results

Each method used the same 200 LoCoMo questions and per-conversation token caps as [the previous experiment](../archive-memory/README.md). All 400 original single-turn and pair contexts were reproduced exactly before scoring. The new methods contributed 600 scored cases, including 532 new DeepSeek answers and 68 verified exact matches to prior paired contexts. Two malformed judge responses required retries. Nine archive unit tests passed. Production defaults are unchanged.

| Method | Correct | Answerable | Multi-hop | Temporal | Complete evidence | Mean reader tokens |
|---|---:|---:|---:|---:|---:|---:|
| Denominator | 200 | 159 | 41 | 41 | 156 | |
| Individual fusion | 120 | 80 | 12 | 24 | 97 | 3,177 |
| Adjacent pairs | 130 | 89 | 14 | 26 | 96 | 3,200 |
| Neighbor window | 124 | 83 | 12 | 27 | 93 | 3,183 |
| MMR | 125 | 84 | 13 | 27 | 95 | 3,202 |
| Graph | 124 | 83 | 12 | 27 | 95 | 3,199 |

## What we learned

- **Neighbor windows** adapt [LlamaIndex sentence windows](https://docs.llamaindex.ai/en/stable/examples/node_postprocessor/MetadataReplacementDemo/) to dialogue. Expand each individual hit by one turn on each side within its session. This gained 11 answers and lost 7 against individual fusion, but gained 4 and lost 10 against fixed pairs. In conv-41 question 11 only the window among these four pair/window variants retrieved the cited school career fair turn. Under 1,500 tokens, windows captured all cited turns for 25/62 annotated questions vs 29/62 for pairs. Neighbors compete with other hits.
- **Maximal Marginal Relevance** applies [Carbonell and Goldstein's diversity criterion](https://www.cs.cmu.edu/afs/cs/Web/People/jgc/publication/MMR_DiversityBased_Reranking_SIGIR_1998.pdf) to pairs. It won 3 and lost 8 against pairs. The mean Jaccard overlap of delivered turn IDs with pairs was 88.2%. The penalty changed comparatively little and did not improve multi-source evidence coverage. A dissimilar passage need not supply a missing fact.
- **Graph retrieval** adapts [HippoRAG's personalized PageRank idea](https://arxiv.org/abs/2405.14831) with a graph of similar exchanges. We did not extract entities or relations. This variant won 4 and lost 10 against pairs. It changed the selected turns more than MMR did (74.4% mean overlap), yet both methods retrieved all cited turns on only 16/63 multi-source questions vs 17/63 for pairs. Similarity alone did not reliably connect the needed facts. This result concerns our simplified graph, not the full published system.
- **Reader and judge variability matter.** In conv-47 question 7 all four methods provided the cited turn about Nuuk. Only the paired reader supplied Greenland. In conv-44 question 11, pairs and MMR both qualified a planned sushi order, yet the judge marked only MMR correct. Small differences can reflect inference or grading. Each new arm got one more temporal question right than pairs.

All three share the same embedding model, keyword search and rank fusion. Extra reranking averaged about 1 ms for windows, 4 ms for MMR and 5 ms for graph search. The graph and cosine matrices used 7.52 MB across ten histories and grow quadratically per history. Token counts in the metrics file include reused cases. A single evaluation on ten reused histories cannot establish a general ranking.

## Next experiment

1. Blindly rejudge close disagreements and repeat the reader on fixed contexts to estimate score variation.
2. Test a second retrieval pass that follows named people, events and dates from the first hits. Compare against pairs with identical context caps, including an ablation without relation links. Track all-source recall on 63 multi-source questions, multi-hop accuracy, and extra calls.
3. Confirm any improvement on unseen histories before changing the default.

[Implementation and reproduction](../../../experiments/archive_memory/EXTENSIONS.md) | [Scores](extension-scores.csv) | [Evidence](extension-evidence.csv) | [Wins and losses](extension-paired.csv) | [Metrics](extension-metrics.csv)
